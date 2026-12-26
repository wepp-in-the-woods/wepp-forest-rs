"""Check the cover contrast against USFS NLCD 2021 on the same cell centers."""

import sys
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen

import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.warp import transform

w = Path(sys.argv[1])
for m in ["cedar", "blackwood"]:
    t = pd.read_parquet(w / (m + ".parquet"))
    x, y = transform("EPSG:4326", "EPSG:5070", t.lon, t.lat)
    base = "https://www.mrlc.gov/geoserver/ows?service=WCS&version=2.0.1&request=GetCoverage&coverageId=mrlc_download__nlcd_tcc_conus_2021_v2021-4&format=image/tiff"
    url = (
        base
        + f"&subset=X({int(min(x)) - 90},{int(max(x)) + 90})&subset=Y({int(min(y)) - 90},{int(max(y)) + 90})"
    )
    print(url, flush=True)
    path = w / (m + "-tcc.tif")
    if not path.exists():
        path.write_bytes(urlopen(url, timeout=50).read())
    print(sha256(path.read_bytes()).hexdigest())
    with rio.open(path) as z:
        assert z.crs.to_epsg() == 5070 and z.count == 1
        print(z.shape, z.transform, z.crs, z.nodata)
        a = z.read(1)[rio.transform.rowcol(z.transform, x, y)]
        ok = a <= 100
        print(m, ok.mean(), a[ok].mean(), np.unique(a[~ok]))
        pd.DataFrame({"tcc": np.where(ok, a, np.nan)}).to_parquet(
            w / (m + "-tcc.parquet")
        )
