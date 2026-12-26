"""Paired continuous station runs, timed repeats and instrumented checkpoint replays."""

import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from build_heat import HERE

# isort: split
from replay_compaction import ARMS, KEYS, SITES, compare, one, run, verify


def timed(args):
    work, _, controls, site, key, arm, _, _ = args
    rows = run(args)
    path = Path(str(site)) / key / arm / "out"
    compare(work / "creep" / path, controls / path)
    return rows


if __name__ == "__main__":
    work, stations, archive = [Path(x).resolve() for x in sys.argv[1:4]]
    controls = archive / "creep"
    verify(stations)
    jobs = [
        (s, m, k)
        for k in ["hp-daily", *[i for i in KEYS if i != "hp-daily"]]
        for s in SITES.index
        for m in "DS"
    ]
    with ProcessPoolExecutor(16) as pool:
        if sys.argv[4:] == ["audit"]:
            list(
                pool.map(
                    one,
                    [
                        (work / "thermal", stations, s, m, k, 0, True)
                        for s, m, k in jobs
                    ],
                )
            )
        else:
            (work / "creep").mkdir()
            for arm in ARMS:
                shutil.copy2(controls / arm, work / "creep" / arm)
            tests = [(s, m + "-" + k, a) for s, m, k in jobs for a in ARMS]
            rows = pool.map(
                timed,
                [
                    (work, stations, controls, *test, i, ["creep", "thermal"])
                    for i, test in enumerate(tests)
                ],
            )
            pd.DataFrame(item for job in rows for item in job).to_csv(
                HERE / "timing.csv", index=False, float_format="%.6f"
            )
