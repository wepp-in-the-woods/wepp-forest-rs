"""Check B2 peaks against the paired outlet and a finite lateral storage budget."""
import csv
from collections import Counter
from datetime import date, datetime, timedelta
from decimal import Decimal
from math import fsum, pi
from pathlib import Path
import sys

from ceiling import full_rate, peak_layers
from timing import records

# Round both allowances UP to a micrometre. All balance arithmetic is in mm.
RATE = Decimal("2.605")
STORE = Decimal("0.786")


def check_limits(steps):
    # DRAIN selects a suffix of the profile for the connected K average.
    # A perched band's overlap cannot exceed the whole profile transmissivity.
    for mode in ("daily", "hourly"):
        layers = peak_layers(steps, mode, 1., 10.)
        assert abs(layers[-1][0] - 1.4) < .000001
        trans = [fsum(l[1]*l[6]*3.6e6 for l in layers[i:]) for i in range(8)]
        mean = [t/fsum(l[1] for l in layers[i:]) for i, t in enumerate(trans)]
        connected = full_rate(max(mean), 1., 10.)
        perched = 24*4*trans[0]*1./10**2
        assert max(connected, perched) + .00001 < float(RATE)
        print(mode, "max suffix K mm/h, connected and perched bounds mm/day",
              max(mean), connected, perched)
    assert 1000*pi*.05**2/10 < float(STORE)


def read_flows(cache):
    rows = records(cache, 49569036)
    header = next(rows)
    assert [header[k] for k in ("B", "B2", "B4")] == ["Precip (mm)"] + ["Discharge (mm)"]*2
    result = []
    for i, row in enumerate(rows):
        stamp = datetime.strptime(row[""], "%m/%d/%Y %H:%M")
        assert stamp == datetime(2015, 1, 1) + timedelta(days=i)
        values = [Decimal(row[k]) for k in ("B", "B2", "B4")]
        assert all(x.is_finite() and x >= 0 for x in values)
        result.append((stamp.date(), *values))
    assert result[-1][0] == date(2022, 12, 31)
    return result


def check_operations(cache):
    operations = []
    for row in records(cache, 49613214):
        if row["site"] not in ("B1", "B3") or row["prac-1tice"].strip() != "Drain":
            continue
        stamp = row["date"]
        day = datetime.strptime(stamp, "%m/%d/%Y" if len(stamp.split("/")[-1]) == 4 else "%m/%d/%y").date()
        if day.year == 2018:
            operations.append((row["site"], day.isoformat(), row["notes from producer"].split()[0]))
    assert operations == [(site, "2018-"+day, action)
                          for site, opening in (("B1", "09-12"), ("B3", "08-05"))
                          for day, action in (("03-17", "opened"), ("06-06", "closed"), (opening, "opened"))]


def budget(demands, rate, storage):
    """Largest interval shortfall without carry-in, then total unmet with finite storage."""
    stock = storage
    unmet = deficit = largest = 0
    start = 0
    window = None
    for i, demand in enumerate(demands):
        # Start full. Allow today's inflow to serve today's demand directly.
        # Keep all unused inflow up to capacity, with no other losses.
        available = stock + rate
        unmet += max(0, demand - available)
        stock = min(storage, max(0, available - demand))
        deficit += demand - rate
        if deficit <= 0:
            deficit = 0
            start = i+1
        elif deficit > largest:
            largest = deficit
            window = (start, i)
    return largest, window, unmet


def summarize(label, rows):
    days, rain, b2, b4 = zip(*rows, strict=True)
    peak = max(range(len(rows)), key=b2.__getitem__)
    first = next((i for i, q in enumerate(b2) if q > RATE), None)
    largest, window, unmet = budget(b2, RATE, STORE)
    half = budget([q/2 for q in b2], RATE, STORE)[2]
    if window:
        i, j = window
        assert largest == sum(b2[i:j+1]) - RATE*(j-i+1)
        critical = [days[i], days[j], sum(rain[i:j+1]), sum(b2[i:j+1]), sum(b4[i:j+1])]
    else:
        critical = [""]*5
    return [label, days[0], days[-1], len(rows), sum(rain), sum(b2), sum(b4),
            sum(q > RATE for q in b2), sum(q > RATE and r > RATE for q, r in zip(b2, b4)),
            *([days[first], b2[first], b4[first]] if first is not None else [""]*3),
            days[peak], b2[peak], b4[peak], *critical, largest, unmet, half]


def main():
    cache, steps, dest = map(Path, sys.argv[1:])
    cache.mkdir(exist_ok=True)
    check_limits(steps)
    check_operations(cache)
    flows = read_flows(cache)
    split = [day for day, _, _, _ in flows if date(2018, 8, 6) <= day <= date(2018, 9, 11)]
    counts = Counter(r["SITE"] for r in records(cache, 49569033)
                     if r["OUTLET"] == "Subsurface" and r["SITE"] in ("B2", "B4")
                     and datetime.strptime(r["Date - Time"], "%m/%d/%Y %H:%M").date() in split)
    print("split sample rows B2 and B4", counts["B2"], counts["B4"])
    assert not any(q for day, _, _, q in flows if day in split)
    print("B4 positive dates bracketing split",
          max(day for day, _, _, q in flows if q and day < split[0]),
          min(day for day, _, _, q in flows if q and day > split[-1]))
    windows = [
        ("record", "2015-01-01", "2022-12-31"),
        ("scored", "2015-10-01", "2018-09-30"),
        ("later", "2019-01-01", "2022-12-31"),
        ("open_peak", "2017-05-04", "2017-05-06"),
        ("both_closed", "2018-06-07", "2018-08-04"),
        ("split", "2018-08-06", "2018-09-11"),
        ("both_open", "2018-09-13", "2018-10-19"),
    ]
    with dest.open("x") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("window start end days rain_mm B2_mm B4_mm B2_over_days both_over_days "
                        "first_over B2_first_mm B4_first_mm peak B2_peak_mm B4_at_peak_mm "
                        "critical_start critical_end critical_rain_mm critical_B2_mm critical_B4_mm "
                        "required_store_mm unmet_mm unmet_half_mm".split())
        for label, first, last in windows:
            rows = [r for r in flows if first <= r[0].isoformat() <= last]
            assert (rows[0][0].isoformat(), rows[-1][0].isoformat()) == (first, last)
            writer.writerow(summarize(label, rows))


if __name__ == "__main__":
    main()
