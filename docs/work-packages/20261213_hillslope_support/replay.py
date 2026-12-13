"""Re-run the archived stops with two isolated copies and compare daily runoff."""
import argparse
import csv
import math
import os
from pathlib import Path
import resource
import subprocess
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path.insert(0, str(REPO / "tools"))
from stage_hillslope import ROOT, stage


def execute(folder, row, binary, config, native, prepare=None):
    deck = stage(row, folder)
    if prepare is not None:
        prepare(deck)
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    if config:
        env.update(WEPP_WQ_CONFIG=str(deck.parent / config),
                   WEPP_WQ_BUDGET_FILE=str(folder / "ledger.csv"))
    cmd = [binary] if native else [binary, "run", deck.name]
    with deck.open("rb") as control, (folder / "log").open("wb") as log, (
        folder / "daily.csv"
    ).open("wb") as out:
        run = subprocess.run(cmd, cwd=deck.parent, stdin=control, env=env,
                             stdout=log if native else out, stderr=log, timeout=300)
    message = (folder / "log").read_text(errors="replace")
    if native:
        if "denitrification.model must be stock or soiln" in message:
            return "unsupported coupled"
        if run.returncode or "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" not in message:
            return f"stopped ({run.returncode})"
    elif run.returncode:
        return message.strip().splitlines()[-1]
    return "ok"


def compare(folder, row, field="runoff_mm", wat_index=5):
    start = int(row["first_year"])
    ofes = int(row["ofes"])
    end = start + int(row["years"])
    count = ofes * sum(365 + (y % 4 == 0 and (y % 100 != 0 or y % 400 == 0))
                       for y in range(start, end))
    native = {}
    wat, = (folder / "forest/output").glob("*.wat.dat")
    with wat.open() as stream:
        for line in stream:
            v = line.split()
            if v and v[0].isdigit():
                ofe, day, year = map(int, v[:3])
                native[ofe, year, day] = float(v[wat_index])
    if len(native) != count:
        raise ValueError(f"{wat} has {len(native)} keys, expected {count}")
    biggest = -1.
    rust_total = forest_total = 0.
    with (folder / "rust/daily.csv").open() as stream:
        for r in csv.DictReader(stream):
            key = (int(r["ofe"]), int(r["simulation_year"]) + start - 1, int(r["julian_day"]))
            rust = float(r[field])
            forest = native.pop(key)
            if not (math.isfinite(rust) and math.isfinite(forest)):
                raise ValueError(f"nonfinite {field} at {key}")
            rust_total += rust
            forest_total += forest
            delta = abs(rust - forest)
            if delta > biggest:
                biggest = delta
                worst = (*key, rust, forest)
    if native:
        raise ValueError(f"unmatched native keys in {folder}")
    return [count, *worst, round(biggest, 10), round(rust_total, 10), round(forest_total, 10)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    parser.add_argument("chemistry", type=Path)
    parser.add_argument("--rust", type=Path, default=REPO / "target/release/wepp-forest-rs")
    parser.add_argument("--only", nargs="+", type=int, help="one-based case numbers in stops.csv")
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    work = args.work.resolve()
    work.mkdir(parents=True)
    with (ROOT / "inventory.csv").open() as f:
        inventory = {r["run"]: r for r in csv.DictReader(f)}
    with (HERE.parent / "20261213_parity_hillslopes/stops.csv").open() as f:
        stops = list(csv.DictReader(f))
    with (work / "results.csv").open("w", newline="") as out:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow("case run chemistry rust forest rows ofe year julian rust_mm forest_mm max_abs_mm rust_sum_mm forest_sum_mm".split())
        for i, stop in enumerate(stops, 1):
            if args.only and i not in args.only:
                continue
            row = inventory[stop["run"]]
            config = row["wq_config"]
            for label in [str(i), f"{i}-water"]:
                folder = work / label
                binary = args.chemistry if config else args.forest
                forest = execute(folder / "forest", row, binary.resolve(), config, True)
                rust = execute(folder / "rust", row, args.rust.resolve(), config, False)
                stats = compare(folder, row) if forest == rust == "ok" else [""] * 9
                writer.writerow([label, row["run"], config, rust, forest, *stats])
                out.flush()
                if forest != "unsupported coupled":
                    break
                config = ""


if __name__ == "__main__":
    main()
