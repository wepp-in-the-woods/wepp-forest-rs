"""Compare Rust with completed Forest contour_window/replay.py histories."""
import argparse
import csv
import datetime
import math
from pathlib import Path
import shutil
import subprocess

from replay import REPO

FIELDS = ("runoff_mm", "soil_water_total_mm", "sed_leave_kg_m")


def native(folder):
    rows = {}
    for line in (folder / "H2.wat.dat").read_text().splitlines():
        v = line.split()
        if v and v[0].isdigit():
            ofe, day, year = map(int, v[:3])
            key = ofe, year, day
            assert key not in rows
            rows[key] = [float(v[5]), float(v[20]), 0.]
    # SLOSS counts side export for a held row in EBE. The ELEMENT toe
    # field is zero on such days. P2 is a single OFE.
    for line in (folder / "H2.ebe.dat").read_text().splitlines():
        v = line.split()
        if v and v[0].isdigit():
            day, month, year = map(int, v[:3])
            jd = datetime.date(year, month, day).timetuple().tm_yday
            rows[1, year, jd][2] += float(v[12])
    return rows


def rust(folder, source):
    folder.mkdir()
    runs = folder / "runs"
    shutil.copytree(source, runs, ignore=shutil.ignore_patterns("wepp_observe.*"))
    (folder / "output").mkdir()
    with (folder / "daily.csv").open("wb") as out:
        subprocess.run([REPO / "target/release/wepp-forest-rs", "run", "p2.run"],
                       stdout=out, cwd=runs, check=True, timeout=60)
    rows = {}
    with (folder / "daily.csv").open() as f:
        for r in csv.DictReader(f):
            key = tuple(int(r[k]) for k in ("ofe", "simulation_year", "julian_day"))
            assert key not in rows
            rows[key] = [float(r[k]) for k in FIELDS]
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("histories", type=Path, help="Forest replay output containing fixed/")
    parser.add_argument("work", type=Path)
    args = parser.parse_args()
    args.work.mkdir()
    results = {}
    with (args.work / "window.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("case field ofe year day rust forest max_abs rust_sum forest_sum".split())
        for case in sorted((args.histories / "fixed").iterdir()):
            a = rust(args.work / case.name, case / "runs")
            b = native(case / "output")
            assert a.keys() == b.keys() == {(1, 1, day) for day in range(1, 366)}
            assert all(math.isfinite(x) for model in (a, b) for v in model.values() for x in v)
            results[case.name] = a
            for i, field in enumerate(FIELDS):
                k = max(a, key=lambda key: abs(a[key][i] - b[key][i]))
                writer.writerow([case.name, field, *k, a[k][i], b[k][i],
                                 round(abs(a[k][i] - b[k][i]), 10),
                                 *(round(sum(v[i] for v in r.values()), 10) for r in (a, b))])
    for day in range(1, 60):
        k = 1, 1, day
        assert results["dated"][k] == results["grade"][k] == results["field"][k]
        assert results["storm-future"][k] == results["storm-field"][k]
    assert results["legacy"] == results["full"]
    for case, reference in (("before", "field"), ("after", "field"),
                            ("start", "legacy"), ("end", "legacy")):
        assert results[case][1, 1, 8] == results[reference][1, 1, 8], case
    assert results["released"][1, 1, 1] == results["storm-legacy"][1, 1, 1]
    assert results["released"][1, 1, 2][2] > 0.
    assert results["released"][1, 1, 2] != results["storm-legacy"][1, 1, 2]


if __name__ == "__main__":
    main()
