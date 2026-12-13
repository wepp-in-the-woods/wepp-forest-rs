"""Replay the first complete P181 season before the independent perennial stop."""
import argparse
import csv
import datetime
import math
import re
import subprocess
from pathlib import Path

from replay import ROOT, REPO, execute

STOP = "perennial stand still alive at transition on OFE 1, year 2, day 1"


def cover(deck):
    path = deck.with_suffix(".man")
    text = path.read_text()
    initial = "1.10000 0.00000 200 92"
    assert text.count(initial) == 1
    path.write_text(text.replace(initial, "1.10000 0.20000 200 92"))


def season(folder, row, forest, rust, prepare):
    native_status = execute(folder / "forest", row, forest, "", True, prepare)
    rust_status = execute(folder / "rust", row, rust, "", False, prepare)
    if (native_status, rust_status) != ("ok", STOP):
        raise RuntimeError((native_status, rust_status))
    runs = folder / "rust/runs"
    result = subprocess.run([rust, "run", "p181.run", "--output", "harvest"],
                            cwd=runs, text=True, capture_output=True, timeout=300)
    assert result.returncode and result.stderr.strip() == STOP
    grain = {(int(r["ofe"]), 2008, int(r["julian_day"])): float(r["harvested_kg_m2"])
             for r in csv.DictReader(result.stdout.splitlines()) if r["simulation_year"] == "1"}
    log = (folder / "forest/log").read_text().split("SIMULATION YEAR =")[1]
    native_grain = {(int(o), 2008, int(d)): float(v) for d, o, v in re.findall(
        r"ANNUAL CROP HARVEST DATE\s+(\d+) -- plane\s+(\d+) yield\s+([.\d]+)", log)}
    assert len(grain) == len(native_grain) == 17
    yield "grain_kg_m2", grain, native_grain

    with (folder / "rust/daily.csv").open() as stream:
        daily = {(int(r["ofe"]), 2007 + int(r["simulation_year"]), int(r["julian_day"])): r
                 for r in csv.DictReader(stream)}
    output = folder / "forest/output"
    wat, sed = {}, {}
    with (output / "H181.wat.dat").open() as stream:
        for line in stream:
            v = line.split()
            if v and v[0].isdigit() and v[2] == "2008":
                wat[int(v[0]), 2008, int(v[1])] = v
    with (output / "H181.element.dat").open() as stream:
        for line in stream:
            v = line.split()
            if v and v[0].isdigit() and v[3] == "1":
                day = datetime.date(2008, int(v[2]), int(v[1])).timetuple().tm_yday
                sed[int(v[0]), 2008, day] = float(v[23])
    assert len(daily) == 19 * 366 and daily.keys() == wat.keys()
    for field, index in (("runoff_mm", 5), ("soil_water_total_mm", 20)):
        yield field, {k: float(r[field]) for k, r in daily.items()}, {k: float(v[index]) for k, v in wat.items()}
    yield "sed_leave_kg_m", {k: float(r["sed_leave_kg_m"]) for k, r in daily.items()}, {
        k: sed.get(k, 0.) for k in daily}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    parser.add_argument("--rust", type=Path, default=REPO / "target/release/wepp-forest-rs")
    args = parser.parse_args()
    with (ROOT / "inventory.csv").open() as stream:
        row, = (r for r in csv.DictReader(stream) if r["run"] == "hangman/hybrid/p181.run")
    work = args.work.resolve()
    work.mkdir(parents=True)
    with (work / "metrics.csv").open("w", newline="") as metrics, (work / "grain.csv").open("w", newline="") as events:
        summary = csv.writer(metrics, lineterminator="\n")
        grain = csv.writer(events, lineterminator="\n")
        summary.writerow("case field rows ofe year day rust forest max_abs rust_sum forest_sum".split())
        grain.writerow("case ofe year day rust_kg_m2 forest_kg_m2".split())
        for name, prepare in (("stock", None), ("cover", cover)):
            for field, a, b in season(work / name, row, args.forest.resolve(), args.rust.resolve(), prepare):
                assert a.keys() == b.keys()
                assert all(math.isfinite(a[k]) and math.isfinite(b[k]) for k in a)
                if field == "grain_kg_m2":
                    grain.writerows([name, *k, a[k], b[k]] for k in a)
                k = max(a, key=lambda k: abs(a[k] - b[k]))
                summary.writerow([name, field, len(a), *k, a[k], b[k], round(abs(a[k]-b[k]), 9),
                                  math.fsum(a.values()), math.fsum(b.values())])


if __name__ == "__main__":
    main()
