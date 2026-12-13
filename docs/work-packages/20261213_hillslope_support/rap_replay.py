"""Reproduce the full-period MIPA comparisons from the vendored deck."""
import argparse
import csv
from datetime import date
from pathlib import Path
import math
import os
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[3]
DECK = ROOT / "diagnostics/hillslopes/cloud/mi/mipa-rap-20261103/wepp/runs"
FIELDS = {
    "runoff_mm": 5, "transpiration_mm": 6, "evaporation_mm": 7,
    "deep_percolation_mm": 9, "lateral_flow_mm": 12, "snow_water_mm": 15,
    "qofe_mm": 16, "soil_water_total_mm": 20,
}
CASES = {
    "mipa": (300, ()),
    "daily": (300, ("wepp_ui.txt",)),
    "ordinary": (300, ("cancov.txt",)),
    "observed": (302, ("simfire.txt",)),
    "transformed": (303, ()),
    "grass": (403, ()),
    "shrub": (201, ()),
}


def execute(folder, binary, case, native):
    code, omitted = CASES[case]
    runs = folder / "runs"
    shutil.copytree(DECK, runs)
    (folder / "output").mkdir()
    for name in omitted:
        (runs / name).unlink()
    soil = runs / "p1.sol"
    if code != 300:
        text, count = re.subn(r"('forest'\s+)300\b", rf"\g<1>{code}", soil.read_text())
        assert count == 2
        soil.write_text(text)
    if native:
        (runs / "wepp_observe.on").touch()
    args = [binary] if native else [binary, "run", "p1.run"]
    with (runs / "p1.run").open("rb") as deck, (folder / "log").open("wb") as log, (
            folder / "daily.csv").open("wb") as out:
        env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
        subprocess.run(args, cwd=runs, stdin=deck, stdout=log if native else out,
                       stderr=log, env=env, timeout=300, check=True)
    if native and b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" not in (folder / "log").read_bytes():
        raise RuntimeError(f"Forest did not finish {case}")


def compare(folder, case, writer):
    native = {}
    for line in (folder / "forest/output/H1.wat.dat").read_text().splitlines():
        x = line.split()
        if x and x[0].isdigit():
            i, j, y = map(int, x[:3])
            key = (i, y, j)
            assert key not in native
            native[key] = {name: float(x[c]) for name, c in FIELDS.items()}
            native[key].update(peak_mm_h=0., sed_leave_kg_m=0.)
    for line in (folder / "forest/output/H1.element.dat").read_text().splitlines()[2:]:
        x = line.split()
        if x:
            i, d, m, y = map(int, x[:4])
            stamp = date(1985+y, m, d)
            row = native[i, stamp.year, stamp.timetuple().tm_yday]
            row["peak_mm_h"] = max(row["peak_mm_h"], float(x[7]))
            row["sed_leave_kg_m"] += float(x[-3])
    rust = {}
    with (folder / "rust/daily.csv").open() as stream:
        for row in csv.DictReader(stream):
            key = (int(row["ofe"]), 1985+int(row["simulation_year"]), int(row["julian_day"]))
            assert key not in rust
            rust[key] = row
    assert rust.keys() == native.keys() and len(rust) == 25568
    for ofe in (1, 2):
        keys = sorted(k for k in native if k[0] == ofe)
        for name in native[keys[0]]:
            def delta(k):
                return abs(float(rust[k][name]) - native[k][name])
            key = max(keys, key=delta)
            values = [native[key][name], float(rust[key][name]), delta(key)]
            values.extend(sum(float(rows[k][name]) for k in keys) for rows in (native, rust))
            assert all(map(math.isfinite, values))
            writer.writerow([case, name, *key, *(f"{x:.11g}" for x in values)])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("rust", type=Path)
    parser.add_argument("scratch", type=Path)
    args = parser.parse_args()
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow("case quantity ofe year julian forest rust max_abs forest_sum rust_sum".split())
    for case in CASES:
        folder = args.scratch / case
        execute(folder / "forest", args.forest.resolve(), case, True)
        execute(folder / "rust", args.rust.resolve(), case, False)
        compare(folder, case, writer)
