"""Use the S13 survey sampler unchanged for every available paired snow stock."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from stage import BLACK, HERE

sys.path.insert(0, str(BLACK / "spatial"))
from compare import grid_rows


def main(root, terrain, archive):
    runs = {
        p.parent.name: np.load(p)
        for p in sorted((root / "blackwood").glob("*/survey.npz"))
    }
    assert len(runs) == 8
    rows, cover = grid_rows(
        terrain,
        archive,
        {k: v["swe"] for k, v in runs.items()},
        {k: v["depth"] for k, v in runs.items()},
        list(runs),
    )
    assert (
        pd.DataFrame(cover).to_csv(index=False, float_format="%.10g")
        == (BLACK / "spatial/coverage.csv").read_text()
    )
    x = pd.DataFrame(rows)
    for k in ("start", "end", "close"):
        x[k] = x[k].astype(str)
    old = pd.read_csv(BLACK / "spatial/comparison.csv")
    keys = [c for c in old if not c.startswith(("D", "S", "F"))]
    pd.testing.assert_frame_equal(x[keys], old[keys], rtol=1e-9)
    expected = pd.read_csv(HERE / "surveys.csv")
    pd.testing.assert_frame_equal(
        x.loc[x.group == "all", expected.columns].reset_index(drop=True),
        expected,
        rtol=1e-9,
    )
    for c in old:
        if c.startswith("F"):
            x[c] = old[c]
    x.to_csv(HERE / "grids.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
