"""Check all 159 Grand Lake channel histories and retain selected water rows."""
import argparse
import csv
from datetime import date, timedelta
from math import fsum, isfinite
from pathlib import Path


def water(path):
    records = {}
    with path.open() as stream:
        for line in stream:
            parts = line.split()
            if not parts or not parts[0].isdigit():
                continue
            key = tuple(map(int, parts[:4]))
            values = list(map(float, parts[4:]))
            if key in records or len(values) != 6 or not all(map(isfinite, values)):
                raise ValueError(f"invalid water record {key} in {path}")
            records[key] = values
    return records


def check(forest, rust, output):
    first = None
    selected = []
    losses = [[], []]
    start = date(2020, 1, 1)
    days = (date(2023, 1, 1) - start).days
    for offset in range(days):
        day = start + timedelta(days=offset)
        year, j = day.year, day.timetuple().tm_yday
        for channel in range(1, 160):
            element = 301 + channel
            key = year, j, element, channel
            f, r = forest[key], rust[key]
            event = year == 2022 and j == 91
            if event:
                losses[0].append(f[4])
                losses[1].append(r[4])
            changed = f[1] != r[1] and first is None
            if changed:
                first = key
            if (changed or (year == 2020 and j == 1 and element == 357)
                    or (year == 2020 and j == 160 and element in (433, 434, 460))
                    or (event and (abs(f[4] - r[4]) > 2 or element in (445, 460)))):
                selected.append([*key, *f, *r])
    if len(forest) != days * 159 or forest.keys() != rust.keys():
        raise ValueError("unexpected channel keys")
    print("First outflow difference", first)
    print("2022/091 losses in m³", *(fsum(series) for series in losses))
    with output.open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        fields = ("inflow", "outflow", "storage", "baseflow", "loss", "balance")
        writer.writerow(["year", "julian_day", "element", "channel"] +
                        [f"{model}_{field}_m3" for model in ("forest", "rust") for field in fields])
        writer.writerows(selected)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest_chanwb", "rust_chanwb", "output_csv"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    check(water(args.forest_chanwb), water(args.rust_chanwb), args.output_csv)
