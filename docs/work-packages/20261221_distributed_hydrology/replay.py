"""Compare two release executables from the repository root in fresh scratch."""
import argparse
import calendar
import csv
import hashlib
import math
from pathlib import Path
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor

sys.path.insert(0, "tools")
from stage_hillslope import ROOT, stage
from convert_run import stage_control

HERE = Path(__file__).parent
with (ROOT / "inventory.csv").open() as stream:
    inventory = list(csv.DictReader(stream))
with (HERE.parent / "20261214_hourly_event/verified.csv").open() as stream:
    prior = list(csv.DictReader(stream))
cases = [int(r["id"]) for r in prior if r["balance"] == "hourly" and int(r["ofes"]) > 1]
assert len(cases) == 424
daily = [int(r["id"]) for r in prior if r["balance"] == "daily"]
excluded = [17, 1569, 1570, 1575, 1576, 1577, 1579, 1580, 1581]
fields = ["runoff_mm", "qofe_mm", "surface_runon_mm", "peak_mm_h", "sed_leave_kg_m"]


def dates(start, years, n):
    for year in range(start, start+years):
        for j in range(1, 366+calendar.isleap(year)):
            for ofe in range(1, n+1):
                yield ofe, year, j


def compare(folder, year, years, n):
    largest = {}
    totals = {k: [0., 0.] for k in fields}
    count = 0

    def key(r):
        return int(r["ofe"]), year+int(r["simulation_year"])-1, int(r["julian_day"])

    with (folder/"control.csv").open() as a, (folder/"trial.csv").open() as b:
        for date, x, y in zip(dates(year, years, n), csv.DictReader(a), csv.DictReader(b), strict=True):
            assert date == key(x) == key(y)
            count += 1
            for k in fields:
                left, right = float(x[k]), float(y[k])
                assert math.isfinite(left+right) and min(left, right) >= 0
                gap = abs(right-left)
                if k not in largest or gap > largest[k][0]:
                    largest[k] = (gap, *date, x[k], y[k])
                if date[0] == n:
                    totals[k][0] += left
                    totals[k][1] += right
    return [count, *(v for k in fields for v in (*largest[k][1:], *totals[k]))]


def distributed_control(deck):
    trial = deck.with_name("distributed.toml")
    trial.write_text("distributed_hydrology = true\n" + deck.read_text())
    return trial


def history(idx, folder, args):
    if idx in ("H", "P"):
        deck = next((folder/"runs").glob("*.run.toml"))
        year, years, n = (1987, 34, 19) if idx == "H" else (2000, 16, 3)
    else:
        row = inventory[idx-1]
        path = folder/"runs"/Path(row["run"]).name
        if not path.exists():
            stage(row, folder)
        year, years, n = (int(row[k]) for k in ("first_year", "years", "ofes"))
    selected = idx not in daily+excluded
    modes = [("control", args.control), ("trial", args.trial)]
    if selected:
        modes.append(("unselected", args.trial))
    for name, binary in modes:
        done = folder / (name+".seconds")
        if done.exists():
            continue
        if isinstance(idx, int):
            wq = None
            if row["wq_config"]:
                wq = dict(config=row["wq_config"], budget=folder/(name+".wq.csv"))
            deck = stage_control(path, water_quality=wq)
        control = distributed_control(deck) if name == "trial" and selected else deck
        cmd = [binary.resolve(), "run", control]
        if idx == "H":
            cmd.extend(["--trace", "9", "48"])
        with (folder/(name+".csv")).open("wb") as out, (folder/(name+".log")).open("wb") as log:
            start = time.monotonic()
            subprocess.run(cmd, stdout=out, stderr=log, cwd=deck.parent, check=True)
            elapsed = time.monotonic()-start
        done.write_text(f"{elapsed:.3f}")
    plain = "unselected" if selected else "trial"
    for suffix in ("csv", "wq.csv"):
        base = folder/f"control.{suffix}"
        if base.exists():
            assert base.read_bytes() == (folder/f"{plain}.{suffix}").read_bytes(), (idx, suffix)
    if not selected:
        check = subprocess.run([args.trial.resolve(), "run", distributed_control(stage_control(path))],
                               capture_output=True)
        assert check.returncode and not check.stdout and b"distributed_hydrology" in check.stderr
    data = compare(folder, year, years, n)
    seconds = [(folder/(mode+".seconds")).read_text() for mode in ("control", "trial")]
    return [idx, *seconds, *data]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scratch", type=Path)
    parser.add_argument("control", type=Path)
    parser.add_argument("trial", type=Path)
    parser.add_argument("ids", nargs="*")
    parser.add_argument("--jobs", type=int, default=8)
    args = parser.parse_args()
    work = args.scratch.absolute()
    work.mkdir(parents=True, exist_ok=True)
    stamp = work/"executables"
    hashes = "".join(hashlib.sha256(p.read_bytes()).hexdigest()+"\n" for p in (args.control, args.trial))
    if stamp.exists() and stamp.read_text() != hashes:
        parser.error("use new scratch for different executables")
    stamp.write_text(hashes)
    ids = [int(i) if i.isdigit() else i for i in args.ids] or cases+daily+excluded+[1]
    failures = []

    def run(idx):
        folder = work / str(idx)
        try:
            values = history(idx, folder, args)
            print(idx, "done", flush=True)
            return values
        except Exception as error:
            print(idx, "FAILED", error, flush=True)
            failures.append(idx)

    with ThreadPoolExecutor(args.jobs) as pool:
        results = list(pool.map(run, ids))
    with (work/"pairs.csv").open("w") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["id", "control_s", "trial_s", "rows",
                         *(f"{k}_{c}" for k in fields for c in
                           ("ofe", "year", "j", "control", "trial", "terminal_control", "terminal_trial"))])
        writer.writerows(row for row in results if row)
    if failures:
        sys.exit(f"Failed cases: {failures}")


if __name__ == "__main__":
    main()
