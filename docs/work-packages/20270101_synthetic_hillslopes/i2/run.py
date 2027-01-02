"""Rebuild the I2 subset from pinned I0 inputs and audit the production trace."""

import sys
from pathlib import Path

study = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(study), str(study / "i0")]
from cases import GRADES, WIDTH

from diagnostics import launch


def scenarios():
    for grade in GRADES:
        yield grade + "-single-F"
        for shape in WIDTH:
            stem = grade + "-" + shape + "-"
            for soil in ["FFF", "shallow", "deep"]:
                yield stem + soil
            if shape != "equal":
                for soil in ["shallow-mean", "deep-mean"]:
                    yield stem + soil
    yield "straight-free-uniform"
    yield "straight-free-shallow"


def jobs():
    return [(name, f"C{k}") for name in scenarios() for k in range(1, 6)]


if __name__ == "__main__":
    launch(
        Path(sys.argv[1]).resolve(), sys.argv[2], (f"{name}-{k}" for name, k in jobs())
    )
