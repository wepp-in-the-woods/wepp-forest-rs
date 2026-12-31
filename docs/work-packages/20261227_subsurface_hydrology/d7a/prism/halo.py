"""Acquire remaining cell centers for bilinear interpolation at Blackwood centroids."""

import sys
from pathlib import Path
import numpy as np
import pandas as pd
from acquire import X, Y, STEP, mapping, download


def stencil():
    locations = mapping()
    x = (locations.centroid_lon - X) / STEP - 0.5
    y = (Y - locations.centroid_lat) / STEP - 0.5
    frames = []
    for i in (0, 1):
        for j in (0, 1):
            col = np.floor(x).astype(int) + i
            row = np.floor(y).astype(int) + j
            frames.append(
                pd.DataFrame(
                    dict(
                        cell="r" + row.astype(str) + "c" + col.astype(str),
                        lon=X + (col + 0.5) * STEP,
                        lat=Y - (row + 0.5) * STEP,
                        weight=(1 - abs(x - col)) * (1 - abs(y - row)),
                    )
                )
            )
    f = pd.concat(frames).sort_index()
    assert f.weight.between(0, 1).all()
    np.testing.assert_allclose(f.groupby(level=0).weight.sum(), 1, atol=1e-15, rtol=0)
    return f


if __name__ == "__main__":
    root = Path(sys.argv[1]) / "halo"
    root.mkdir(parents=True, exist_ok=True)
    f = stencil()
    f.to_csv(root / "weights.csv")
    cells = f[~f.cell.isin(mapping().cell)].drop_duplicates("cell").sort_values("cell")
    print("Additional cells", len(cells), flush=True)
    for year in range(1981, 2026, 5):
        download(root, cells, year, year + 4)
