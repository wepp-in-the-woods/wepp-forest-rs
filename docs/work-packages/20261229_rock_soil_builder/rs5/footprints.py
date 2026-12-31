"""Reconstruct the archived project assignment at native pixel centers."""

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio

HERE = Path(__file__).resolve().parent
R0 = HERE.parents[1] / "20261229_rock_outcrop/r0/results"


def sha(file):
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def extract(code, root, out):
    cedar = code == "CE"
    rasters = [
        "dem/topaz/SUBWTA.ARC" if cedar else "dem/wbt/subwta.tif",
        "watershed/mofe.tif",
        "soils/ssurgo.tif",
    ]
    files = rasters + [
        "watershed/hillslopes.parquet",
        "soils/soils.parquet",
        "landuse.nodb",
    ]
    hashes = {f: sha(root / f) for f in files}
    data = []
    for f in rasters:
        with rasterio.open(root / f) as ds:
            if not data:
                origin = ds.transform
                crs = ds.crs
            t = ds.transform
            assert (t.a, t.e, t.b, t.d, ds.crs) == (origin.a, origin.e, 0, 0, crs)
            assert abs(t.c - origin.c) < t.a / 2 and abs(t.f - origin.f) < t.a / 2
            data.append(ds.read(1))
    h = pd.read_parquet(root / files[3]).set_index("topaz_id")
    soil = pd.read_parquet(root / files[4]).set_index("wepp_id")
    land = json.loads((root / files[5]).read_bytes())["py/state"]
    topo, ofe, key = data
    mask = np.isin(topo, h.index)
    pixels = pd.DataFrame(
        {
            "hill": h.loc[topo[mask], "wepp_id"].to_numpy(dtype=int),
            "ofe": ofe[mask].astype(int),
            "mukey": key[mask].astype(int),
        }
    )
    assert len(pixels) == (192583 if cedar else 29532)
    assert pixels.mukey.min() > 0 and pixels.ofe.min() > 0
    counts = pixels.value_counts().sort_index().rename("pixels").reset_index()
    if cedar:
        pd.testing.assert_frame_equal(
            counts, pd.read_csv(R0 / "footprints.csv"), check_dtype=False
        )
    units = sorted(map(str, counts.mukey.unique()))
    assert len(units) == (14 if cedar else 34)
    (out / f"{code}.keys").write_text(json.dumps(units))
    hills = {}
    for topaz, r in h.sort_values("wepp_id").iterrows():
        hill = int(r.wepp_id)
        factors = land["domlc_mofe_d"][str(topaz)]
        planes = []
        for i, rows in counts[counts.hill == hill].groupby("ofe"):
            assert i == len(planes) + 1
            lu = factors[str(i)]
            weights = {str(v.mukey): int(v.pixels * t.a**2) for v in rows.itertuples()}
            planes.append(
                {
                    "selected": lu,
                    "effective": lu,
                    "authority": "landcover",
                    "weights_m2": weights,
                    "area_m2": sum(weights.values()),
                }
            )
        assert len(factors) == len(planes)
        hills[hill] = planes
    assert sum(map(len, hills.values())) == (1904 if cedar else 2335)
    cols = ["wepp_id", "slope_scalar", "length", "elevation", "aspect", "area"]
    h[cols].join(soil.mukey, on="wepp_id").to_csv(
        out / f"{code}.terrain", index_label="topaz"
    )
    (out / f"{code}.json").write_text(
        json.dumps(
            {"hills": hills, "hashes": hashes, "raster": hashes[rasters[-1]]},
            sort_keys=True,
        )
    )
    print(code, len(hills), len(counts), len(units), len(pixels))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("cedar", "blackwood", "out"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    extract("CE", a.cedar, a.out)
    extract("BL", a.blackwood, a.out)
