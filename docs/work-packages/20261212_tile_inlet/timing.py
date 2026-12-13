"""Measure B2 observation support and the upper bound on discharge overlap."""
import argparse
from collections import Counter
import csv
from datetime import date, datetime, timedelta
from decimal import Decimal
from hashlib import md5
import io
from math import fsum
from pathlib import Path
from urllib.request import urlopen

FILES = {
    49569033: "f6b59abefa02a567266e0b5c2d873f80",
    49569036: "be5b8515c016a93e2cac44c10cbaa7b6",
    49613214: "123817b977a240af6781c248f73ee856",
}


def records(cache, number):
    path = cache / f"{number}.csv"
    if not path.exists():
        with urlopen(f"https://ndownloader.figshare.com/files/{number}", timeout=60) as response:
            data = response.read()
        if md5(data).hexdigest() != FILES[number]:
            raise ValueError(f"Expected ECB-WQ v1 file {number}")
        with path.open("xb") as out:
            out.write(data)
    data = path.read_bytes()
    if md5(data).hexdigest() != FILES[number]:
        raise ValueError(f"Unexpected content in {path}")
    return csv.DictReader(io.StringIO(data.decode("utf-8-sig")))


def overlap(observed, simulated, days):
    """Maximum common depth when each parcel may move at most days in either direction.

    Spend the oldest available volume first. A younger parcel remains eligible
    at least as long, so exchanging their order cannot reduce future matches.
    """
    if days < 0 or len(observed) != len(simulated):
        raise ValueError("Expected equal calendars and nonnegative tolerance")
    obs, sim = list(observed), list(simulated)
    total = i = j = 0
    while i < len(obs) and j < len(sim):
        if i + days < j or obs[i] == 0:
            i += 1
        elif j + days < i or sim[j] == 0:
            j += 1
        else:
            used = min(obs[i], sim[j])
            total += used
            obs[i] -= used
            sim[j] -= used
    return total


def audit(cache, region):
    def stamp(value):
        return datetime.strptime(value, "%m/%d/%Y %H:%M")

    with (region / "daily-targets.csv").open() as stream:
        targets = list(csv.DictReader(stream))
    days = [date.fromisoformat(r["date"]) for r in targets]
    assert days == [date(2015, 10, 1) + timedelta(days=i) for i in range(1096)]
    operations = {}
    for r in records(cache, 49613214):
        if r["site"] == "B1" and r["prac-1tice"].strip() == "Drain":
            fmt = "%m/%d/%Y" if len(r["date"].split("/")[-1]) == 4 else "%m/%d/%y"
            day = datetime.strptime(r["date"], fmt).date()
            assert day not in operations and not r["metric amount"].strip()
            operations[day] = r["notes from producer"].strip()
    with (region / "drain-operations.csv").open() as stream:
        assert operations == {date.fromisoformat(r["date"]): r["producer_note"] for r in csv.DictReader(stream)}
    samples = sorted(stamp(r["Date - Time"]) for r in records(cache, 49569033)
                     if r["SITE"] == "B2" and r["OUTLET"] == "Subsurface")
    samples = [s for s in samples if days[0] <= s.date() <= days[-1]]
    counts = Counter(s.date() for s in samples)
    flow = records(cache, 49569036)
    assert next(flow)["B2"] == "Discharge (mm)"
    water = {stamp(r[""]).date(): r for r in flow}
    for day, target in zip(days, targets, strict=True):
        state = "change" if day in operations else operations[max(d for d in operations if d < day)].split()[0]
        assert state in ("change", "opened", "closed")
        assert target["inferred_drain_state"] == ("open" if state == "opened" else state)
        assert counts[day] == int(target["B2_sample_rows"])
        assert float(water[day]["B2"]) == float(target["tile_mm"])
        assert float(water[day]["B"]) == float(target["precip_mm"])
    gaps = [b-a for a, b in zip(samples, samples[1:])]
    print("Samples, dates, consecutive gaps exactly 48 h, gaps shorter than 6 h",
          len(samples), len(counts), gaps.count(timedelta(hours=48)),
          sum(g < timedelta(hours=6) for g in gaps))
    for n, label in enumerate(("none", "one", "multiple")):
        selected = [d for d in days if min(counts[d], 2) == n]
        print(label, "dates, rows, recorded mm, positive flow days", len(selected),
              sum(counts[d] for d in selected), fsum(float(water[d]["B2"]) for d in selected),
              sum(float(water[d]["B2"]) > 0 for d in selected))
    return days, targets


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "replay", "cache"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    args.cache.mkdir(exist_ok=True)
    region = args.forest / "docs/work-packages/20261206_weppwq_measured_fields/regional/eastern-corn-belt"
    days, targets = audit(args.cache, region)
    obs = [Decimal(r["tile_mm"]) for r in targets]
    for mode in ("daily", "hourly"):
        with (args.replay / mode / "daily.csv").open() as stream:
            history = {}
            for i, r in enumerate(csv.DictReader(stream)):
                d = date(2013 + int(r["simulation_year"]), 1, 1) + timedelta(days=int(r["julian_day"])-1)
                assert r["ofe"] == "1" and d == date(2014, 1, 1) + timedelta(days=i)
                history[d] = r
        assert len(history) == 1826
        sim = [Decimal(history[d]["tile_mm"]) for d in days]
        assert min(obs + sim) >= 0
        assert all(abs(float(history[d]["precipitation_mm"]) - float(t["precip_mm"])) < .0051
                   for d, t in zip(days, targets, strict=True))
        for lag in (0, 1, 3, 7, 30, len(days)-1):
            matched = overlap(obs, sim, lag)
            print(mode, lag, "days, matched mm, unmatched observed and simulated mm",
                  matched, sum(obs)-matched, sum(sim)-matched)
        for start in (date(2015, 12, 28), date(2017, 5, 4)):
            i = days.index(start)
            print(mode, start, "3-day observed, modeled, modeled ±3 extra days, rain, QOFE, sample rows",
                  sum(obs[i:i+3]), sum(sim[i:i+3]), sum(sim[i-3:i+6]),
                  sum(Decimal(t["precip_mm"]) for t in targets[i:i+3]),
                  sum(Decimal(history[d]["qofe_mm"]) for d in days[i:i+3]),
                  sum(int(t["B2_sample_rows"]) for t in targets[i:i+3]))


if __name__ == "__main__":
    main()
