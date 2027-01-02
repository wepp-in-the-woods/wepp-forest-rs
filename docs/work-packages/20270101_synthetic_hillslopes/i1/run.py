"""Rebuild the I1 subset from pinned I0 inputs and audit the production trace."""

import sys
from pathlib import Path

study = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(study), str(study / "i0")]
from cases import GRADES, WIDTH

from diagnostics import launch


def jobs():
    for g in GRADES:
        for w in [*WIDTH, "single"]:
            for c in "FB":
                for k in range(1, 7):
                    yield g, w, c, f"C{k}"


def key(g, w, c, k):
    return f"{g}-{w}-{c if w == 'single' else c * 3}-{k}"


if __name__ == "__main__":
    launch(Path(sys.argv[1]).resolve(), sys.argv[2], (key(*args) for args in jobs()))
