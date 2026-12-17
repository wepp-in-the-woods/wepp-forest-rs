"""Check the MR-14 calendar, prefix, channel peaks and terminal sediment bridge."""

import argparse
import ast
import calendar
import csv
import math
import re
from itertools import groupby
from pathlib import Path

import pyarrow.parquet as pq


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def table(folder, name):
    return pq.read_table(folder / (name + ".parquet"))


def date(row):
    return int(row["year"]), int(row.get("julian", row.get("day")))


def check_prefix(stop, full):
    for path in stop.rglob("*.csv"):
        other = full / path.relative_to(stop)
        with other.open("rb") as stream:
            assert stream.read(path.stat().st_size) == path.read_bytes(), path
    for path in stop.rglob("*.parquet"):
        if "loss" in path.name:  # Includes aggregates over different histories.
            continue
        short = pq.read_table(path)
        assert short.equals(pq.read_table(full / path.relative_to(stop)).slice(0, len(short))), path


def check_dates(folder, last_year):
    expected = [(y, j) for y in range(2020, last_year + 1)
                for j in range(1, 366 + calendar.isleap(y))]
    slots = rows(folder / "records.csv")
    assert list(map(date, slots)) == [(y, j) for y in range(2020, last_year + 1)
                                      for j in range(1, 367)]
    records = []
    for r in slots:
        y, j = date(r)
        if j == 366 and not calendar.isleap(y):
            assert r["kind"] == "NoEvent" and all(float(r[k]) == 0 for k in r
                                                  if k not in ("year", "day", "kind")), r
        else:
            records.append(r)
    inlet = rows(folder / "inlet.csv")
    physical = table(folder, "output/interchange/H.pass").to_pylist()
    rain = table(folder, "output/interchange/H.wat").to_pylist()
    for report in (records, inlet, physical, rain, rows(folder / "boundary.csv")):
        assert list(map(date, report)) == expected, folder
    totals = {y: [] for y in range(2020, last_year + 1)}
    for r, i, p in zip(records, inlet, physical, strict=True):
        for field in ("surface_m3", "lateral_m3", "baseflow_m3"):
            assert float(r[field]) == float(i[field]), (date(r), field)
        assert float(r["hour_max_m3"]) / 3600 == p["peakro"] == float(r["peak_m3_s"]), r
        totals[p["year"]].append(p["tdet"] - float(r["det_kg"]))
    print(folder.name, len(slots), "slots,", len(expected), "real dates")
    print("physical minus completed kg by year", {y: math.fsum(v) for y, v in totals.items()})
    precip = {date(r): r["P"] for r in rain}
    for key, mm in [((2020, 59), 40), ((2020, 60), 40), ((2020, 366), 80),
                    ((2021, 1), 0), ((2021, 365), 40), ((2022, 1), 40)]:
        if key[0] <= last_year:
            assert precip[key] == mm, key
    delta = math.fsum(x for values in totals.values() for x in values)
    if last_year == 2021:
        log = (folder / "daily.csv.log").read_text()
        assert "pending_rain_m=0.04 " in log
        mobile = ast.literal_eval(re.search(r"mobile_kg=(\[.*?\])", log)[1])
        delta -= math.fsum(mobile)
    # Each HBP scalar detachment is rounded to the nearest 1e-9 kg.
    events = sum(r["kind"] == "Event" for r in records)
    assert abs(delta) <= events * 0.5e-9, delta
    return expected


def check_peaks(folder, expected):
    for name in ("chanwb", "ebe_pw0"):
        assert table(folder / "peak/interchange", name).equals(
            table(folder / "steps/interchange", name)), name
    daily = table(folder, "peak/interchange/chan.out").to_pylist()
    samples = table(folder, "steps/interchange/chan.out").to_pylist()
    opening = 0.
    for key, report, (sample_day, group) in zip(expected, daily, groupby(samples, date), strict=True):
        assert date(report) == sample_day == key
        points = [(s["Time (s)"], s["Peak_Discharge (m^3/s)"]) for s in group]
        if points != [(86400, 0.)]:
            assert [t for t, _ in points] == list(range(600, 86401, 600)), key
        if key == (2021, 3):
            # An actual positive tie in the two Parquet writers.
            best = max(q for _, q in points)
            assert best > 0 and [t for t, q in points if q == best][:2] == [64800, 68400]
            assert report["Time (s)"] == 64800
        # WSHCHR gives equal positive endpoints priority over the entering ordinate.
        peak = max(opening, max(q for _, q in points))
        time = next((t for t, q in points if q == peak and peak > 0), 0)
        assert (report["Time (s)"], report["Peak_Discharge (m^3/s)"]) == (time, peak), key
        if key in ((2020, 366), (2021, 1), (2021, 365), (2022, 1)):
            print(key, time, "s", peak, "m³/s")
        opening = points[-1][1]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    stop, full = args.root / "stop", args.root / "full"
    check_prefix(stop, full)
    check_dates(stop, 2021)
    check_peaks(full, check_dates(full, 2022))
