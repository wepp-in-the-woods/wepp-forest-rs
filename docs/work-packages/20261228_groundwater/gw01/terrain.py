"""Cross-check the supplied profile against a finer USGS terrain product."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import transform


def main(grid, out):
    samples = pd.read_csv(
        Path(__file__).resolve().parents[2] / "20261228_sediment/spatial/terrain.csv"
    )
    at = samples[samples.element == 821].iloc[0]
    offsets = np.arange(-30, 151, 10)
    across = np.arange(-30, 31, 10)
    east, north = np.meshgrid(at.x + offsets, at.y + across)
    with rasterio.open(grid) as f:
        x, y = transform("EPSG:32610", f.crs, east.flatten(), north.flatten())
        data = np.array([v[0] for v in f.sample(zip(x, y), masked=True)]).reshape(
            east.shape
        )
        assert np.isfinite(data).all() and data.min() > 0
        print(f.crs, f.res)
    profile = pd.DataFrame(data.T, columns=["z_" + str(a) for a in across])
    profile.insert(0, "offset_east_m", offsets)
    profile["low_30m"] = data.min(axis=0)
    profile["low_10m"] = data[2:5].min(axis=0)
    profile.to_csv(out, index=False, float_format="%.9f")
    print(
        profile.loc[
            [0, 3, 6, 9, 12, 15, 18], ["offset_east_m", "z_0", "low_10m", "low_30m"]
        ]
    )


if __name__ == "__main__":
    main(*sys.argv[1:])
