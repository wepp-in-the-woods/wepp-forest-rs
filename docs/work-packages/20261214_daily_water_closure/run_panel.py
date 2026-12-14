"""Run instrumented native models on the archived panel in fresh scratch."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261214_hillslope_balances"))
from study import PANEL, ROOT, run

if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    with (ROOT / "inventory.csv").open() as stream:
        rows = dict(enumerate(csv.DictReader(stream), 1))
    names = sys.argv[2:] or ["old", "forest", "parent", "fix"]
    if "old" in names:
        # The panel driver looks for the April executable under release/.
        (work / "release").mkdir()
        (work / "release/wepp_260430").symlink_to(work / "old/src/wepp_hill")
    with ThreadPoolExecutor(6) as pool:
        jobs = [
            pool.submit(run, work, i, rows[i], name)
            for name in names
            for i in (PANEL if name in ("old", "forest") else [1600])
        ]
        for job in jobs:
            job.result()
