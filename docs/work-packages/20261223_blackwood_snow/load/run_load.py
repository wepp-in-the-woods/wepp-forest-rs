"""Replay the archived two-regime control beside two viscous laws."""

import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from build_load import HERE

# isort: split
from replay_compaction import ARMS, KEYS, SITES, compare, one, run, verify

LAWS = ["tracked", "isothermal", "creep"]


def timed(args):
    work, _, controls, site, key, arm, _, _ = args
    results = run(args)
    relative = Path(str(site)) / key / arm / "out"
    compare(work / "tracked" / relative, controls / relative)
    return results


if __name__ == "__main__":
    work, stations, previous = (Path(p).resolve() for p in sys.argv[1:4])
    controls = previous / "tracked"
    verify(stations)
    sites = [784, *[s for s in SITES.index if s != 784]]
    cases = [
        (s, m, k)
        for s in sites
        for k in ["hp-daily", *[j for j in KEYS if j != "hp-daily"]]
        for m in "DS"
    ]
    with ProcessPoolExecutor(22) as pool:
        if sys.argv[4:] == ["audit"]:
            jobs = [
                (work / law, stations, s, m, k, 0, True)
                for s, m, k in cases
                for law in LAWS[1:]
            ]
            list(pool.map(one, jobs))
        else:
            (work / "tracked").mkdir()
            for a in ARMS:
                shutil.copy2(controls / a, work / "tracked" / a)
            jobs = [(s, m + "-" + k, a) for s, m, k in cases for a in ARMS]
            results = pool.map(
                timed,
                [(work, stations, controls, *j, i, LAWS) for i, j in enumerate(jobs)],
            )
            pd.DataFrame(row for group in results for row in group).to_csv(
                HERE / "timing.csv", index=False, float_format="%.6f"
            )
