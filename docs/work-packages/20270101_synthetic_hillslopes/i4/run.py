"""Use the same frozen deck for each schedule and compare ordinary output files."""

import sys
from pathlib import Path

study = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(study), str(study / "i0")]
from cases import matrix

from diagnostics import launch

steps = (
    "map-map-F",
    "map-distance-F",
    "map-area-F",
    "common-BBFF",
    "common-FFFF",
    "head",
    "spread",
    "one",
    "omit",
)
burn = ("map-map-B", "map-distance-B", "map-area-B", "common-BBBB")
profiles = [
    f"{grade}-{step}" for grade in ("convex", "concave") for step in (*steps, *burn)
]
assert len(profiles) == 26 and set(profiles) <= dict(matrix()).keys()
jobs = [f"{name}-C{k}" for name in profiles for k in range(1, 7)]
if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    launch(root, sys.argv[2], jobs, root / "stock/hashes.csv")
