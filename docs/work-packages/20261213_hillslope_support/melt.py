"""Stage complete connected-melt histories and compare the two Rust builds with Forest."""
import argparse
import csv
import datetime
import math
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from replay import HERE, ROOT, REPO, execute


FIELDS = ("runoff_mm", "peak_mm_h", "sed_leave_kg_m")


def forest_values(output, first):
    element, = output.glob("*.element.dat")
    wat, = output.glob("*.wat.dat")
    events = {}
    with element.open() as stream:
        for line in stream:
            v = line.split()
            if v and v[0].isdigit():
                ofe, day, month, simulation = map(int, v[:4])
                date = datetime.date(first + simulation - 1, month, day)
                key = ofe, date.year, date.timetuple().tm_yday
                assert key not in events
                events[key] = float(v[7]), float(v[-3])
    with wat.open() as stream:
        for line in stream:
            v = line.split()
            if v and v[0].isdigit():
                ofe, julian, year = map(int, v[:3])
                key = ofe, year, julian
                yield key, (float(v[5]), *events.pop(key, (0., 0.)))
    assert not events


def rust_values(path, first):
    with path.open() as stream:
        reader = csv.reader(stream)
        header = next(reader)
        indices = [header.index(f) for f in FIELDS]
        for v in reader:
            key = int(v[0]), first + int(v[1]) - 1, int(v[2])
            yield key, tuple(float(v[i]) for i in indices)


def compare(args):
    folder, row, *_ = args
    first, years, ofes = (int(row[x]) for x in ("first_year", "years", "ofes"))
    start = datetime.date(first, 1, 1)
    expected = (datetime.date(first + years, 1, 1) - start).days * ofes
    results = []
    for label in ("forest", "parent"):
        if label == "parent" and row["run"] == "watchlist/p45/p45.run":
            continue
        other = (forest_values(folder / "forest/output", first) if label == "forest"
                 else rust_values(folder / "parent/daily.csv", first))
        rust = rust_values(folder / "rust/daily.csv", first)
        totals = [[0., 0.] for _ in FIELDS]
        changed = [0] * len(FIELDS)
        largest = [-1.] * len(FIELDS)
        worst = [None] * len(FIELDS)
        count = 0
        for (key, a), (other_key, b) in zip(rust, other, strict=True):
            if count % ofes == 0:
                date = start + datetime.timedelta(days=count // ofes)
                julian = date.timetuple().tm_yday
            assert key == other_key == (1 + count % ofes, date.year, julian), (row["run"], key, other_key)
            count += 1
            for i, (x, y) in enumerate(zip(a, b)):
                assert math.isfinite(x) and math.isfinite(y)
                delta = abs(x - y)
                changed[i] += delta > 0.
                totals[i][0] += x
                totals[i][1] += y
                if delta > largest[i]:
                    largest[i] = delta
                    worst[i] = (*key, x, y)
        assert count == expected
        for i, field in enumerate(FIELDS):
            results.append([row["run"], label, field, count, changed[i], *worst[i],
                            round(largest[i], 12), *(round(t, 10) for t in totals[i])])
    return results




def run(args):
    folder, row, native, old, new = args
    for name, binary in (("forest", native), ("rust", new), ("parent", old)):
        status = execute(folder / name, row, binary, "", name == "forest")
        if name == "parent" and row["run"] == "watchlist/p45/p45.run":
            assert status == "Invalid erosion operand erosion.wave1.peakro_m_s", status
        else:
            assert status == "ok", (row["run"], name, status)
    return row["run"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--rust", type=Path, default=REPO / "target/release/wepp-forest-rs")
    parser.add_argument("--compare-only", action="store_true")
    args = parser.parse_args()
    with (ROOT / "inventory.csv").open() as stream:
        data = {row["run"]: row for row in csv.DictReader(stream)}
    names = (HERE / "melt_runs.txt").read_text().splitlines()
    jobs = [(args.work / str(i), data[name], args.forest.resolve(),
             args.parent.resolve(), args.rust.resolve()) for i, name in enumerate(names)]
    with ProcessPoolExecutor(10) as pool:
        if not args.compare_only:
            for name in pool.map(run, jobs):
                print(name, flush=True)
        with (args.work / "metrics.csv").open("w", newline="") as out:
            writer = csv.writer(out, lineterminator="\n")
            writer.writerow("run comparator field rows changed ofe year day rust other max_abs rust_sum other_sum".split())
            for results in pool.map(compare, jobs):
                writer.writerows(results)


if __name__ == "__main__":
    main()
