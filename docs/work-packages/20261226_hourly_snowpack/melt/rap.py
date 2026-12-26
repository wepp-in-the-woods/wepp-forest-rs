"""Sample the RAP v3 shrub and tree bands at modeled hillslope cell centers."""

import sys
from hashlib import sha256
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.warp import transform
from rasterio.windows import Window


def layout(root, m):
    sub = "dem/topaz/SUBWTA.ARC" if m == "cedar" else "dem/wbt/subwta.tif"
    paths = [sub, "watershed/mofe.tif", "watershed/hillslopes.parquet", "dem/dem.tif"]
    for f in paths:
        print(m, sha256((root / f).read_bytes()).hexdigest(), f)
    h = pd.read_parquet(root / paths[2]).set_index("topaz_id").wepp_id
    with (
        rio.open(root / sub) as src,
        rio.open(root / paths[1]) as z,
        rio.open(root / paths[3]) as elev,
    ):
        assert src.shape == z.shape == elev.shape and src.transform == z.transform
        assert z.crs == elev.crs and z.crs.to_epsg() == 32610
        ofe = z.read(1)
        topo = src.read(1)
        valid = ofe > 0
        assert np.isin(topo[valid], h.index).all()
        ij = np.where(valid)
        x, y = z.xy(*ij)
        lon, lat = transform(z.crs, "EPSG:4326", x, y)
        data = pd.DataFrame(
            {
                "hill": h.loc[topo[valid]].values.astype(int),
                "ofe": ofe[valid],
                "elevation": elev.read(1)[rio.transform.rowcol(elev.transform, x, y)],
                "lon": lon,
                "lat": lat,
            }
        )
        print(
            m,
            len(data),
            data.hill.nunique(),
            len(data.groupby(["hill", "ofe"])),
            len(data) * z.res[0] ** 2,
            flush=True,
        )
    return data


def read(src, data, bands):
    r, c = rio.transform.rowcol(src.transform, data.lon.to_numpy(), data.lat.to_numpy())
    r, c = np.array(r), np.array(c)
    box = Window(c.min(), r.min(), np.ptp(c) + 1, np.ptp(r) + 1)
    raw = src.read(bands, window=box)
    print("window", box, sha256(raw.tobytes()).hexdigest(), flush=True)
    return raw[:, r - r.min(), c - c.min()].astype(float)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    groups = {
        m: layout(Path(f), m) for m, f in zip(["blackwood", "cedar"], sys.argv[2:4])
    }
    for m, t in groups.items():
        t.to_parquet(out / (m + ".parquet"))
    for yr in sys.argv[4:]:
        url = (
            "https://rangeland.ntsg.umt.edu/data/rap/rap-vegetation-cover/v3/vegetation-cover-v3-"
            + yr
            + ".tif"
        )
        with (
            rio.Env(
                GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                GDAL_HTTP_TIMEOUT=45,
                GDAL_HTTP_MAX_RETRY=2,
            ),
            rio.open("/vsicurl/" + url) as src,
        ):
            print(url, src.crs, src.nodata, flush=True)
            assert src.crs.to_epsg() == 4326 and src.count == 6
            for m, t in groups.items():
                shrub, tree = read(src, t, [5, 6])
                assert (np.maximum(shrub, tree) <= 100).all()
                print(
                    yr,
                    m,
                    "shrub tree sum over100",
                    shrub.mean(),
                    tree.mean(),
                    (tree + shrub).mean(),
                    np.mean(tree + shrub > 100),
                    flush=True,
                )
                pd.DataFrame({"shrub": shrub, "tree": tree}).to_parquet(
                    out / f"{m}-{yr}.parquet"
                )
