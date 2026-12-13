"""Exercise standalone Forest options on copies of the checked barley rotation."""
import argparse
import csv
from decimal import Decimal
import os
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[3]
FILES = {
    "sprinkler.fix": "95.7\n1 1 2\n1 180 1\n0.000005 0.025 1\n1 0 0\n",
    "sprinkler.dep": ("95.7\n1 1 1\n0.01 0.03\n1 0.000005 1 0.3 1 150 1 210 1\n"
                      "1 0 0 0 0 0 0 0 0\n"),
    "furrow.fix": "95.7\n1 2 2\n1 180 1\n1\n0.001 0 3600\n1 0 0\n",
    "furrow.dep": ("95.7\n1 2 1\n0.01\n1 1 0.003 3600 1 0.5 0.3 150 1 210 1\n"
                   "1 1 0 0 1 0 0 0 0 0 0\n"),
}
OPTIONS = {
    "sprinkler-fixed": ["sprinkler.fix"],
    "sprinkler-depletion": ["sprinkler.dep"],
    "sprinkler-both": ["sprinkler.dep", "sprinkler.fix"],
    "furrow-fixed": ["furrow.fix"],
    "furrow-depletion": ["furrow.dep"],
    "furrow-both": ["furrow.dep", "furrow.fix"],
}


def replace(path, before, after):
    old = path.read_text()
    if before not in old:
        raise ValueError(f"missing {before!r} in {path}")
    path.write_text(old.replace(before, after, 1))


def prepare(base, work, case):
    runs = work / "runs"
    shutil.copytree(base, runs)
    (work / "output").mkdir()
    if case.startswith("daily"):
        (runs / "wepp_ui.txt").unlink()
        if case == "daily-fixed-ks":
            replace(runs / "p2.sol", "Any comments:\n1 1\n", "Any comments:\n1 0\n")
    if case == "frost-thaw":
        replace(runs / "p2.man", "75 150 0.00000", "75 150 0.15000")
        replace(runs / "p2.man", "0.00000 0.00000 0.10000 0.20000", "0.00000 0.02000 0.10000 0.20000")
    if case == "contour-dated":
        replace(runs / "p2.man", "98.4", "2016.3")
        geometry = "0.00500 0.10000 20.00000 1.00000"
        replace(runs / "p2.man", geometry, geometry + " 60 180")
    if case == "ridge":
        replace(runs / "p2.man", "0.0250 0.1500", "0.1200 0.9000")
    if case == "yield":
        replace(runs / "p2.man", "0.00000 5.00000 0.00000", "0.00000 5.00000 0.30000")
    if case in OPTIONS:
        for name in OPTIONS[case]:
            (runs / name).write_text(FILES[name])
        option = list(OPTIONS).index(case) + 1
        replace(runs / "p2.run", "p2.sol\n0", f"p2.sol\n{option}\n" + "\n".join(OPTIONS[case]))
    return runs


def series(path, column, name):
    lines = [line.split() for line in path.read_text().splitlines()]
    header = next(row for row in lines if row and row[0] == "OFE")
    if header[column] != name:
        raise ValueError(f"unexpected column in {path}")
    data = [row for row in lines if row and row[0] == "1"]
    if [row[1:3] for row in data] != [[str(d), "1"] for d in range(1, 366)]:
        raise ValueError(f"incomplete calendar in {path}")
    return [Decimal(row[column]) for row in data]


def probe(forest, runs, env):
    work = runs.parent
    other = work / "rust"
    shutil.copytree(runs, other)
    native = subprocess.run([forest], input=(runs / "p2.run").read_bytes(), cwd=runs,
                            env=env, capture_output=True, timeout=30, check=True)
    (work / "forest.log").write_bytes(native.stdout + native.stderr)
    if b"WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" not in native.stdout:
        raise ValueError(f"Forest failed in {work}")
    irr = series(work / "output/H2.wat.dat", 18, "Irr")
    frozen = series(work / "output/H2.wat.dat", 14, "frozwt")
    ki = series(work / "output/H2.soil.dat", 9, "Ki")
    harvest = re.search(rb"HARVEST DATE\s+227 .*yield\s+([\d.]+)", native.stdout)
    if work.name.startswith("contour"):
        if work.name == "contour-dated":
            events = re.findall(rb"CONTOUR ROUTING (\w+) ON PLANE\s+1\s+ON DAY\s+(\d+)", native.stdout)
            if events != [(b"ENABLED", b"60"), (b"DISABLED", b"180")]:
                raise ValueError(f"unexpected routing window in {work}")
    elif not harvest:
        raise ValueError(f"no harvest on day 227 in {work}")
    if work.name in OPTIONS and sum(irr) <= 0:
        raise ValueError(f"no water applied in {work}")
    rust = subprocess.run([ROOT / "target/release/wepp-forest-rs", "run", "p2.run"],
                          cwd=other, env=env, capture_output=True, timeout=30)
    (work / "rust.csv").write_bytes(rust.stdout)
    status = rust.stderr.decode().strip() or f"exit {rust.returncode}"
    if not rust.returncode:
        if len(rust.stdout.splitlines()) != 366:
            raise ValueError(f"incomplete Rust output in {work}")
        status = "complete"
    return [sum(x > 0 for x in irr), irr[179], sum(irr), frozen[0], ki[90], harvest[1].decode() if harvest else '', status]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ag_replay", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("forest_hill", type=Path)
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    with (dest / "management.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("case irr_days irr_day180_mm irr_year_mm frozen_day1_mm ki_adj_day91 yield_day227_kg_m2 rust".split())
        for case in ("control", "daily", "daily-fixed-ks", "frost-thaw", "ridge", "yield",
                     "contour-control", "contour-dated", *OPTIONS):
            rotation = ("fallow tilled 0.5% contours" if case.startswith("contour")
                        else "Barley, conventional tillage, Palouse")
            runs = prepare(args.ag_replay / rotation / "runs", dest / case, case)
            writer.writerow([case, *probe(args.forest_hill.resolve(), runs, env)])
            out.flush()


if __name__ == "__main__":
    main()
