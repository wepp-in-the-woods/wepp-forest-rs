"""Re-route exactly the selected hillslope passes at each channel shear."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from fit import select_water, shear
from trial import run, simulate, sites

v, work = (Path(x).resolve() for x in sys.argv[1:3])
site = sys.argv[3]
run.RUST = v / "current"
select_water(v, work, site)


def one(s):
    # Every PM and hillslope input already matches the hydrology choice.
    simulate(
        work / site / "chosen", work / site / f"tau{s}", site, sites[site][1], 1, s, 4
    )


with ThreadPoolExecutor(5) as pool:
    list(pool.map(one, shear[site]))
