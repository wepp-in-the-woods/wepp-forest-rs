"""Repeat the shear screen with original hydrology as a separate control."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fit import shear
from trial import run, simulate, sites

v, work = (Path(x).resolve() for x in sys.argv[1:3])
run.RUST = v / "current"


def one(pair):
    site, s = pair
    simulate(
        v / f"{site}_current",
        work / site / f"control{s}",
        site,
        sites[site][1],
        1,
        s,
        4,
    )


with ThreadPoolExecutor(10) as pool:
    list(pool.map(one, [(site, s) for site in sites for s in shear[site]]))
