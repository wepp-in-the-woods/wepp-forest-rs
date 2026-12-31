"""Follow up non-contracting event changes at fixed 0.5 m surface spacing."""

import sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from fractions import Fraction
from pathlib import Path

from build_column import build
from planes_run import PLANES, expand, home, launch


def tasks():
    return [
        (b, 0.5, 8, "D", n, False)
        for n in [160, 80, 40]
        for b in ["blackwood", "cedar"]
    ]


def run(job):
    work, j = job
    b, t, steps, _, n, _ = j
    dst = home(work, j)
    expand(PLANES / b / "D-room-1", dst, Fraction(80, n))
    binary = work / f"{t}-{steps}" / "model/target/release/wepp-forest-rs"
    launch((0, binary, dst, 1, None))


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    cases = [(work, j) for j in tasks()]
    if len(sys.argv) == 2:
        build((work, 0.5, 8))
        with ThreadPoolExecutor(6) as pool:
            list(pool.map(run, cases))
    else:
        import pandas as pd
        from inspect_planes import one

        with ProcessPoolExecutor(4) as pool:
            rows = list(pool.map(one, cases))
        pd.DataFrame([a for a, b, c in rows]).to_csv(
            work / "half.csv", index=False, float_format="%.12g"
        )
        pd.DataFrame([x for a, b, c in rows for x in b]).to_csv(
            work / "half_events.csv", index=False, float_format="%.12g"
        )
