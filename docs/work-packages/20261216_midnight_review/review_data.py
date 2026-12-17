"""Extract review data from three locked builds. Run from the campaign root."""

import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261216_mr10_mr12_channel"))
sys.path.insert(0, str(HERE.parent / "20261216_mr02_winter"))
from grand_lake import stage
from replay import generate

ENV = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}


def run(model, *args):
    return subprocess.run([model, *args], env=ENV, capture_output=True, check=True)


def save(path, rows):
    with path.open("w") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def winter(root, old, new):
    rows = []
    for label, temps, storm in [("cooling", (-0.5, -2), (3, 3)),
                                ("warming", (-2, -0.5), (3, 3)),
                                ("exact", (-0.5, -2), (2, 2))]:
        folder = root / label
        folder.mkdir()
        deck = generate(folder, temps, storm=storm)
        for name, binary in [("1.0.0", old), ("rollover", new)]:
            daily = run(binary, "run", deck).stdout
            (folder / f"{name}.csv").write_bytes(daily)
            data = list(csv.DictReader(daily.decode().splitlines()))
            assert len(data) == 365 and float(data[22]["snow_water_mm"]) == 0
            for day, temp in zip((24, 25), temps):
                trace = run(binary, "run", deck, "--trace", "1", str(day))
                assert trace.stdout == daily
                (folder / f"{name}-{day}.log").write_bytes(trace.stderr)
                [series] = [line.split("=", 1)[1] for line in trace.stderr.decode().splitlines()
                            if line.startswith("hourly_liquid_m=")]
                hourly = [1000 * v for v in json.loads(series)]
                current = data[day - 1]
                p, liquid, swe = (float(current[k]) for k in
                                  ("precipitation_mm", "liquid_input_mm", "snow_water_mm"))
                # These constant-temperature cases have no melt or sublimation.
                opening = float(data[day - 2]["snow_water_mm"])
                assert len(hourly) == 24 and int(current["julian_day"]) == day
                assert abs(opening + p - swe - liquid) <= 24 * 2**-23 * (p + opening)
                assert abs(math.fsum(hourly) - liquid) <= 24 * 2**-23 * liquid
                if name == "rollover":
                    # Day 24 starts in slot 23. Intersect [22, 22 + duration) with each hour.
                    delivered = [int(22 <= (day-24)*24 + i < 22 + storm[1]) for i in range(24)]
                    assert sum(delivered) == p
                    assert hourly == ([float(x) for x in delivered] if temp > -1 else [0.] * 24)
                rows.append(dict(case=label, model=name, day=day, air_C=temp, received_mm=p,
                                 liquid_mm=liquid, end_swe_mm=swe,
                                 **{f"slot_{i}_liquid_mm": v for i, v in enumerate(hourly, 1)}))
    save(root / "winter.csv", rows)


def route(root, old, paired, new):
    samples, summary = [], []
    folder = root / "channel"
    folder.mkdir()
    stage(folder, "midnight")
    (folder / "output").mkdir()
    path = folder / "output/H1.hbp"
    for minor, producer in [(1, paired), (2, new)]:
        shard = run(producer, "write-pass", folder / "p1.run.toml", "1").stdout
        assert shard[:12] == b"WFPHBP01" + bytes([2, 0, minor, 0])
        path.write_bytes(shard)
        (root / f"2.{minor}.hbp").write_bytes(shard)
        for name, binary in [("1.0.0", old), ("rollover", new)]:
            if minor == 2 and name == "1.0.0":
                continue
            out = folder / f"{name}-2.{minor}"
            run(binary, "watershed", folder / "pw0.run.toml", out, "--threads", "1")
            assert path.read_bytes() == shard
            sets = dict(model=name, hbp=f"2.{minor}")
            early, outlet = [], []
            first = None
            with (out / "sediment_steps.csv").open() as stream:
                for n, row in enumerate(csv.DictReader(stream)):
                    day, i = divmod(n, 144)
                    end = (i + 1) * 600
                    assert tuple(int(row[k]) for k in ("year", "day", "element", "end_s")) == (
                        1, day + 1, 2, end)
                    kg = math.fsum(float(row[f"class{k}_kg"]) for k in range(1, 6))
                    q = float(row["mean_m3_s"])
                    assert math.isfinite(q + kg) and min(kg, q) >= 0
                    outlet.append(kg)
                    t = (day - 59) * 86400 + end  # Relative to midnight at the start of day 60.
                    if kg and first is None:
                        first = t
                    if t <= -1800:
                        early.append(kg)
                    if -3600 <= t <= 7200:
                        samples.append(dict(**sets, end_min=t // 60, mean_m3_s=q, sediment_kg=kg))
            with (out / "sediment_budget.csv").open() as stream:
                budget = list(csv.DictReader(stream))
            assert len(outlet) == 52560 and len(budget) == 365
            assert [int(r["day"]) for r in budget] == list(range(1, 366))
            total = math.fsum(outlet)
            daily = math.fsum(float(r["outlet_kg"]) for r in budget)
            assert abs(total - daily) <= len(outlet) * sys.float_info.epsilon * total
            if minor == 2:
                assert first > -1800 and not any(early)
            summary.append(dict(**sets, first_end_min=first / 60, through_onset_kg=math.fsum(early),
                                annual_kg=total, annual_residual_m3=math.fsum(
                                    float(r["water_residual_m3"]) for r in budget),
                                pass_sha256=hashlib.sha256(shard).hexdigest()))
    save(root / "channel.csv", samples)
    save(root / "budget.csv", summary)


def applications(root, trial):
    rows = []
    for case in ("furrow-early", "furrow-late", "sprinkler-long"):
        for role, name in [("parent", "1.0.0"), ("revised", "rollover")]:
            with (trial / "p2" / role / case / "daily.csv").open() as stream:
                daily = list(csv.DictReader(stream))
            assert len(daily) == 365
            for day in (150, 151, 152):
                row = daily[day - 1]
                assert int(row["julian_day"]) == day
                rows.append(dict(case=case, model=name, day=day, irrigation_mm=row["irrigation_mm"],
                                 irrigation_runoff_mm=row["irrigation_runoff_mm"] if case.startswith("furrow") else "",
                                 sed_leave_kg_m=row["sed_leave_kg_m"]))
    save(root / "irrigation.csv", rows)
    totals = []
    for case, label in [("McCall", "McCall"), ("McMinnville", "McMinnville road"),
                        ("runs", "Single input"), ("corn-soybean-wheat-alfalfa-4yrs-consv-till",
                         "Crop rotation"), ("sprinkler-both", "Sprinkler")]:
        series = []
        for side in ("old", "new"):
            with (trial / "five" / case / "results" / (side + ".boundary")).open() as stream:
                daily = list(csv.DictReader(stream))
            values = {(r["year"], r["day"]): float(r["surface_m3"]) for r in daily}
            assert len(values) == len(daily)
            series.append(values)
        old, new = series
        assert old.keys() == new.keys()
        largest = max(old, key=lambda k: abs(new[k] - old[k]))
        totals.append(dict(history=label, days=len(old), old_m3=math.fsum(old.values()),
                           new_m3=math.fsum(new.values()), largest_day="/".join(largest),
                           change_m3=new[largest] - old[largest]))
    save(root / "histories.csv", totals)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("trial", type=Path, help="compare.sh output directory")
    for role in ("baseline", "paired", "campaign"):
        parser.add_argument(role, type=Path)
    args = parser.parse_args()
    args.root.mkdir()
    winter(args.root.resolve(), args.baseline, args.campaign)
    route(args.root.resolve(), args.baseline, args.paired, args.campaign)
    applications(args.root, args.trial)
