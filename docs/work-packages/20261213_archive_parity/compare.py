"""Check complete paired histories, retaining worst dates and full-period sums."""

import argparse
import calendar
import csv
import datetime
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from run import ROOT

WAT = {
    "runoff_mm": 5,
    "deep_percolation_mm": 9,
    "lateral_flow_mm": 12,
    "snow_water_mm": 15,
    "qofe_mm": 16,
    "soil_water_total_mm": 20,
    "transpiration_mm": 6,
    "evaporation_mm": 7,
    "tile_mm": 17,
    "irrigation_mm": 18,
}
EVAP = list(WAT).index("evaporation_mm")
FIELDS = [*WAT, "peak_mm_h", "sed_leave_kg_m"]
HEADER = [
    "id",
    "field",
    "records",
    "ofe",
    "year",
    "day",
    "forest",
    "rust",
    "abs_diff",
    "forest_sum",
    "rust_sum",
]


def events(path, first):
    result = {}
    with path.open() as stream:
        for line in stream:
            v = line.split()
            # CONTIN format 1200 has no space between EffDur and Enrich.
            if v and v[0].isdigit() and len(v) != 26:
                v = line[:56].split() + line[56:].split()
            if v and v[0].isdigit():
                ofe, day, month, sy = map(int, v[:4])
                date = datetime.date(first + sy - 1, month, day)
                key = ofe, date.year, date.timetuple().tm_yday
                if key in result or len(v) != 26:
                    raise ValueError(line)
                result[key] = float(v[7]), float(v[-3])
    return result


def keys(first, years, ofes):
    for year in range(first, first + years):
        for day in range(1, 366 + calendar.isleap(year)):
            for ofe in range(1, ofes + 1):
                yield ofe, year, day


def history(folder, first, years, ofes):
    out = folder / "forest/output"
    (water,) = out.glob("*.wat.dat")
    (element,) = out.glob("*.element.dat")
    event = events(element, first)
    with water.open() as stream, (folder / "rust/daily.csv").open() as rs:
        reader = csv.reader(rs)
        header = next(reader)
        indices = [header.index(k) if k in header else -1 for k in FIELDS]
        if any(
            i < 0 and k not in ("tile_mm", "irrigation_mm")
            for i, k in zip(indices, FIELDS)
        ):
            raise ValueError(header)
        native = (v for v in map(str.split, stream) if v and v[0].isdigit())
        for key, a, b in zip(keys(first, years, ofes), native, reader, strict=True):
            if (
                (int(a[0]), int(a[2]), int(a[1])) != key
                or len(a) != 25
                or (int(b[0]), first + int(b[1]) - 1, int(b[2])) != key
            ):
                raise ValueError((key, a, b))
            values = [float(a[i]) for i in WAT.values()]
            # Rust reports soil and residue evaporation together.
            values[EVAP] += float(a[8])
            values.extend(event.pop(key, (0.0, 0.0)))
            yield key, values, [float(b[i]) if i >= 0 else 0.0 for i in indices]
    if event:
        raise ValueError(next(iter(event)))


def summarize(i, names, history):
    totals = [[0.0, 0.0] for _ in names]
    worst = [None] * len(names)
    maxima = [-1.0] * len(names)
    count = 0
    for key, a, b in history:
        count += 1
        for j, (x, y) in enumerate(zip(a, b, strict=True)):
            delta = abs(x - y)
            if not math.isfinite(delta):
                raise ValueError((names[j], key, x, y))
            totals[j][0] += x
            totals[j][1] += y
            if delta > maxima[j]:
                maxima[j] = delta
                worst[j] = (*key, x, y)
    return [
        [
            i,
            name,
            count,
            *worst[j],
            format(maxima[j], ".10g"),
            *(format(t, ".12g") for t in totals[j]),
        ]
        for j, name in enumerate(names)
    ]


def compare(task):
    i, folder, row = task
    try:
        return summarize(
            i,
            FIELDS,
            history(folder, *(int(row[k]) for k in ("first_year", "years", "ofes"))),
        )
    except (ValueError, OSError, IndexError, csv.Error) as exc:
        print(i, row["run"], repr(exc), flush=True)
        return []


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--jobs", type=int, default=20)
    parser.add_argument("--only", type=int, nargs="+")
    args = parser.parse_args()
    with (ROOT / "inventory.csv").open() as stream:
        inputs = list(csv.DictReader(stream))
    tasks = []
    expected = set(args.only or range(1, len(inputs) + 1))
    malformed = {1498: "erosion.wave1.slope_point_order", 1501: "tdpt=NaN"}
    fallback = set()
    with (args.work / "status.csv").open() as stream:
        for record in csv.DictReader(stream):
            i = int(record["id"])
            row = inputs[i - 1]
            if i not in expected or record["run"] != row["run"]:
                raise ValueError(record)
            folder = args.work / str(i)
            if i in fallback:
                folder /= "water"
            if record["config"] != ("" if i in fallback else row["wq_config"]):
                raise ValueError(record)
            if i in malformed:
                if (
                    record["forest"] != "stopped (-8)"
                    or malformed[i] not in record["rust"]
                ):
                    raise ValueError(record)
            elif record["forest"] == record["rust"] == "ok":
                tasks.append((i, folder, row))
            elif (
                i in (1482, 1484, 1486)
                and record["config"]
                and record["forest"] == "unsupported coupled"
                and record["rust"] == "ok"
            ):
                fallback.add(i)
                continue
            else:
                raise ValueError(record)
            expected.remove(i)
    if expected:
        raise ValueError(f"Missing results for {sorted(expected)}")
    with ProcessPoolExecutor(args.jobs) as pool:
        results = list(pool.map(compare, tasks))
    with (args.work / "metrics.csv").open("w") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(HEADER)
        for result in sorted(filter(bool, results), key=lambda r: r[0][0]):
            writer.writerows(result)
    if not all(results):
        raise SystemExit("Incomplete comparisons")


if __name__ == "__main__":
    main()
