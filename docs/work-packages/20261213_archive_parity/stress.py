"""Separate nutrient feedback from the water and sediment response on the archive."""

import argparse
import csv
import filecmp
import os
import shutil
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from compare import HEADER, compare
from run import ROOT, execute

MODES = ("coupled", "water", "n", "p", "both")


def clear_overrides():
    for variable in ("REPLAY_STRESS", "DAILY_N", "OMIT_IMMOB"):
        os.environ.pop(variable, None)


def replay(task):
    args, i, row = task
    path = args.work / str(i)
    config = row["wq_config"]
    clear_overrides()

    def run(folder, binary, cfg, native, prepare=None):
        result = execute(folder, row, binary, cfg, native, prepare)
        if result != "ok":
            raise RuntimeError((i, folder, result))

    original = path / "coupled" / "forest"
    trace = path / "trace"
    run(original, args.forest, config, True)
    run(trace, args.observer, config, True)
    for suffix in ("wat", "element"):
        (a,) = (original / "output").glob(f"*.{suffix}.dat")
        b = trace / "output" / a.name
        if not filecmp.cmp(a, b, shallow=False):
            raise ValueError((i, suffix, "observer changed output"))
    series = path / "stress.txt"
    with (trace / "log").open() as stream, series.open("w") as output:
        for line in stream:
            if line.lstrip().startswith("FOLLOW "):
                print(*line.split()[1:], file=output)

    def prepare(deck):
        shutil.copyfile(series, deck.parent / "stress.txt")

    results = []
    modes = MODES + (("daily", "omit", "combined") if i == 1639 else ())
    for mode in modes:
        folder = path / mode
        if mode == "water":
            run(folder / "forest", args.forest, "", True)
            run(folder / "rust", args.rust, "", False)
        elif mode == "coupled":
            run(folder / "rust", args.rust, config, False)
        else:
            folder.mkdir()
            (folder / "forest").symlink_to(original, target_is_directory=True)
            clear_overrides()
            if mode in ("n", "p", "both"):
                os.environ["REPLAY_STRESS"] = mode
            if mode in ("daily", "combined"):
                os.environ["DAILY_N"] = "1"
            if mode in ("omit", "combined"):
                os.environ["OMIT_IMMOB"] = "1"
            run(folder / "rust", args.port, config, False, prepare)
        metrics = compare((i, folder, row))
        if not metrics:
            raise ValueError((i, mode))
        results.extend([mode, *r] for r in metrics)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("work", "forest", "rust", "observer", "port"):
        parser.add_argument(arg, type=lambda p: Path(p).resolve())
    parser.add_argument("--jobs", type=int, default=8)
    parser.add_argument("--only", type=int, nargs="+")
    args = parser.parse_args()
    args.work.mkdir()
    with (ROOT / "inventory.csv").open() as stream:
        inputs = list(csv.DictReader(stream))
    # Only successful coupled controls. Cook's water-only fallbacks have no stress trace.
    with Path(__file__).with_name("status.csv").open() as stream:
        ids = [int(r["id"]) for r in csv.DictReader(stream)
               if r["config"] and r["forest"] == r["rust"] == "ok"]
    if len(ids) != 30 or not set(args.only or []).issubset(ids):
        raise ValueError(ids)
    tasks = [(args, i, inputs[i - 1]) for i in sorted(args.only or ids)]
    with (args.work / "metrics.csv").open("w") as output, ProcessPoolExecutor(args.jobs) as pool:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["mode", *HEADER])
        for rows in pool.map(replay, tasks):
            writer.writerows(rows)


if __name__ == "__main__":
    main()
