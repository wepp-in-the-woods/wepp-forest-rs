"""Run the frozen six-section cover cases and the four area controls."""

import sys
from pathlib import Path

study = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(study), str(study / "i0")]
from cases import GRADES, WIDTH

from diagnostics import launch

covers = ("FFF", "BBB", "RFF", "RBF", "RBB", "FBR")
controls = (
    "receiver-narrow",
    "receiver-wide",
    "forest-rock-head",
    "forest-rock-spread",
)


def jobs():
    profiles = [f"{g}-{w}-{c}" for g in GRADES for w in WIDTH for c in covers]
    for name in [*profiles, *controls]:
        for k in range(1, 7):
            yield f"{name}-C{k}"


if __name__ == "__main__":
    launch(Path(sys.argv[1]).resolve(), sys.argv[2], jobs())
