"""Repeat the S13 spatial comparison with both phase candidates."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "spatial"))
from compare import grid_rows


def main(terrain, inputs, dest):
    runs = {mode: np.load(dest / f"{mode}.npz") for mode in "DS"}
    swe = {mode: a["swe"] for mode, a in runs.items()}
    depths = {mode: a["depth"] for mode, a in runs.items()}
    rows, coverage = grid_rows(terrain, inputs, swe, depths, runs)
    old = HERE.parent / "spatial"
    ref = pd.read_csv(old / "comparison.csv")
    assert (
        pd.DataFrame(coverage).to_csv(index=False, float_format="%.10g")
        == (old / "coverage.csv").read_text()
    )
    trial = pd.DataFrame(rows)
    for k in ("start", "end", "close"):
        trial[k] = trial[k].astype(str)
    keys = [k for k in trial if not k.startswith(("D", "S"))]
    pd.testing.assert_frame_equal(trial[keys], ref[keys], rtol=1e-9)
    for col in trial.columns.difference(keys):
        ref["H" + col] = trial[col]
    ref.to_csv(dest / "grids.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
