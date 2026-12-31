"""Check the source pixels across the two junctions around element 821."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio


def main(project, out):
    channels = project / "watershed/channels.parquet"
    geometry = project / "watershed/channels.geojson"
    channel = pd.read_parquet(channels).set_index("wepp_id")
    features = json.loads(geometry.read_text())["features"]
    points = {
        r["properties"]["topaz_id"]: r["geometry"]["coordinates"] for r in features
    }
    rows = []
    for element in (818, 821, 826):
        topaz = int(channel.at[element, "topaz_id"])
        for x, y in points[topaz]:
            rows.append({"element": element, "topaz": topaz, "x": x, "y": y})
    df = pd.DataFrame(rows)
    assert (df.element == 821).sum() == 1
    names = [
        "dem.tif",
        "wbt/relief.tif",
        "wbt/fvslop.tif",
        "wbt/floaccum.tif",
        "wbt/subwta.tif",
    ]
    files = [project / "dem" / name for name in names]
    for path in [channels, geometry, *files]:
        print(path.name, hashlib.sha256(path.read_bytes()).hexdigest())
    for path in files:
        with rasterio.open(path) as grid:
            assert grid.res == (30.0, 30.0)
            df[path.stem] = [float(v[0]) for v in grid.sample(df[["x", "y"]].values)]
    np.testing.assert_array_equal(df.topaz, df.subwta)
    step = -df.relief.diff().shift(-1) / np.hypot(df.x.diff(), df.y.diff()).shift(-1)
    row = df.element == 821
    np.testing.assert_allclose(step[row], df.fvslop[row], rtol=1e-6)
    np.testing.assert_allclose(step[row], channel.at[821, "slope_scalar"], rtol=1e-6)
    df.to_csv(out / "terrain.csv", index=False, float_format="%.15g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
