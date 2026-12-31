"""Follow column 25 through the February freeze and thaw on both clocks."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from winter_runs import build, replay

# Trace just the selected column. Follow heat flux through the branch decision.
DETAIL = [
    ("frost", "    front_retired: bool,", "    pub(super) watch: bool,\n"),
    ("frost", "            front_retired: false,", "            watch: false,\n"),
    (
        "scheduled",
        "                            f.hour(",
        "                            f.watch=watch && index==24;\n",
    ),
    (
        "frost",
        "        if branch == 1. || branch == 2. {",
        (Path(__file__).with_name("pond.rs.in")).read_text(),
    ),
]

if __name__ == "__main__":
    work, archive = map(Path, sys.argv[1:])
    build(work, archive, DETAIL)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda k: replay(work, archive, ("observed", 1, k, 40)), (8, 16)))
