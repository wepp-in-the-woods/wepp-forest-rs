"""Verify every staged control. Optionally rerun a list of case numbers."""

import csv
import functools
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

pkg = Path(__file__).resolve().parent
sys.path.insert(0, str(pkg.parent / "20261213_hillslope_support"))
sys.path.insert(0, str(pkg.parents[2] / "tools"))
import stage_hillslope
from replay import ROOT, execute

stage_hillslope.inputs = functools.lru_cache(maxsize=None)(stage_hillslope.inputs)
root, binary = (Path(p).resolve() for p in sys.argv[1:3])
subset = set(map(int, sys.argv[3:]))


def run(i, r):
    status = execute(root / str(i), r, binary, r["wq_config"], False)
    return [i, r["balance"], r["ofes"], status]


controls = list(enumerate(csv.DictReader((ROOT / "inventory.csv").open()), 1))
controls.sort(key=lambda p: -int(p[1]["years"]) * int(p[1]["ofes"]))
root.mkdir(parents=True)
with ProcessPoolExecutor(22) as pool, (root / "status.csv").open("w") as f:
    w = csv.writer(f, lineterminator="\n")
    w.writerow(["id", "balance", "ofes", "status"])
    futures = [pool.submit(run, i, r) for i, r in controls if not subset or i in subset]
    for result in as_completed(futures):
        row = result.result()
        if row[-1] != "ok":
            print(row, flush=True)
        w.writerow(row)
        f.flush()
