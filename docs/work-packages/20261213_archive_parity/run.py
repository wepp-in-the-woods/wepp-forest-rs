"""Run verified hillslope inputs in isolated directories. Retain outputs for tracing."""

import argparse
import csv
import functools
import resource
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "tools"))
sys.path.insert(0, str(HERE.parent / "20261213_hillslope_support"))
import stage_hillslope
from replay import ROOT, execute

stage_hillslope.inputs = functools.lru_cache(maxsize=None)(stage_hillslope.inputs)


def run(job):
    i, row, base, forest, chemistry, rust = job
    cfg = row["wq_config"]
    native = chemistry if cfg else forest

    def pair(where, config):
        f = execute(where / "forest", row, native, config, True)
        r = execute(where / "rust", row, rust, config, False)
        return [i, row["run"], config, f, r]

    folder = base / str(i)
    result = pair(folder, cfg)
    rows = [result]
    if cfg and result[3] == "unsupported coupled":
        rows.append(pair(folder / "water", ""))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("work", "forest", "chemistry", "rust"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--jobs", type=int, default=20)
    parser.add_argument("--only", type=int, nargs="+")
    args = parser.parse_args()
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    work = args.work.resolve()
    work.mkdir(parents=True)
    with (ROOT / "inventory.csv").open() as stream:
        inputs = list(csv.DictReader(stream))
    tasks = [
        (
            i,
            row,
            work,
            args.forest.resolve(),
            args.chemistry.resolve(),
            args.rust.resolve(),
        )
        for i, row in enumerate(inputs, 1)
        if not args.only or i in args.only
    ]
    tasks.sort(key=lambda t: -int(t[1]["years"]) * int(t[1]["ofes"]))
    with (work / "status.csv").open("w") as out, ProcessPoolExecutor(args.jobs) as pool:
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["id", "run", "config", "forest", "rust"])
        for rows in pool.map(run, tasks):
            writer.writerows(rows)
            out.flush()


if __name__ == "__main__":
    main()
