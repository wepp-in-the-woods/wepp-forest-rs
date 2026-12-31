"""Reconstruct project-grid cover by sampling each hill pixel center."""

import math
import sqlite3
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import transform
from rasterio.windows import Window
from replay import HERE, put, sha

TCC = "https://www.mrlc.gov/geoserver/mrlc_display/wcs?service=WCS&request=GetCoverage&version=1.0.0&coverage=mrlc_display:nlcd_tcc_conus_2021_v2021-4&format=GeoTIFF&crs=EPSG:3857"
RAP = "https://rangeland.ntsg.umt.edu/data/rap/rap-vegetation-cover/v3/vegetation-cover-v3-{}.tif"
years = [2021, *range(1995, 2004)]


def screen(name, root, db, annual, work):
    rows = []
    # Cached samples are ordered by the original project pixel mask.
    manifest = HERE / "results" / f"{name.lower()}_sources.csv"
    expected = (
        pd.read_csv(manifest).set_index("layer").digest if manifest.exists() else {}
    )

    cache = work / name
    cache.mkdir(exist_ok=True)

    def note(label, path):
        rows.append(
            {
                "basin": name,
                "layer": label,
                "source": str(path.relative_to(root)),
                "digest": sha(path),
            }
        )

    def catalog(path):
        note(path, root / path)
        return pd.read_parquet(root / path).set_index("wepp_id")

    h = catalog("watershed/hillslopes.parquet")
    h = h[["topaz_id", "slope_scalar", "aspect", "elevation"]].copy()
    h["landuse"] = catalog("landuse/landuse.parquet").key
    h["assigned"] = catalog("soils/soils.parquet").raw_mukey.astype(int)
    h.index.name = "hill"
    h = h.sort_index()
    path = "dem/topaz/SUBWTA.ARC" if name == "Cedar" else "dem/wbt/subwta.tif"
    note("subwta", root / path)
    with rasterio.open(root / path) as d:
        top = d.read(1)
        mask = np.isin(top, h.topaz_id)
    y, x = np.where(mask)
    assert len(y) > 0
    p = pd.DataFrame(
        {"hill": h.reset_index().set_index("topaz_id").loc[top[mask], "hill"].values}
    )
    for label, path in [("unit", "soils/ssurgo.tif"), ("forest", "landuse/nlcd.tif")]:
        note(label, root / path)
        with rasterio.open(root / path) as d:
            assert d.shape == mask.shape
            p[label] = d.read(1)[mask].astype(int)
            east, north = d.transform * (x + 0.5, y + 0.5)
            proj = d.crs
            pixel_area = d.transform.a**2
    keys = set(p.unit) | set(h.assigned)
    with sqlite3.connect(
        db.resolve().as_uri() + "?mode=ro&immutable=1", uri=True
    ) as sql:
        comps = pd.read_sql(
            "select mukey,cokey,compname,comppct_r,majcompflag from component where mukey in ("
            + ",".join(map(str, sorted(keys)))
            + ") order by mukey,cokey",
            sql,
        )
    assert keys == set(comps.mukey), keys - set(comps.mukey)
    rock = comps[comps.compname.str.lower().str.startswith("rock outcrop")]
    print(name, "rock labels", rock.compname.unique(), len(p), flush=True)
    put(comps, work / "results" / f"{name.lower()}_shares.csv")
    share = rock.groupby("mukey").comppct_r.sum()
    major = rock[rock.majcompflag.eq("Yes")].mukey.unique()
    h["rock_pct"] = h.assigned.map(share).fillna(0)
    h["group"] = np.select(
        [h.rock_pct.gt(50), h.assigned.isin(major), h.rock_pct.gt(0)],
        ["dominant", "mixed", "minor"],
        default="none",
    )
    p["pct"] = p.unit.map(share).fillna(0)
    p["major"] = p.unit.isin(major)
    h["area_m2"] = p.hill.value_counts() * pixel_area
    assert h.area_m2.notna().all()
    xy = {}

    def positions(crs):
        if crs not in xy:
            xy[crs] = transform(proj, crs, east, north)
        return xy[crs]

    def read(label, url, source, bands, annual=False):
        target = cache / (label + ".npy")
        if target.exists():
            assert label in expected and sha(target) == expected[label], label
            assert all(expected[row["layer"]] == row["digest"] for row in rows)
        else:
            with (
                rasterio.Env(
                    GDAL_DISABLE_READDIR_ON_OPEN="EMPTY_DIR",
                    GDAL_HTTP_MAX_RETRY="3",
                    GDAL_HTTP_RETRY_DELAY="2",
                    GDAL_HTTP_TIMEOUT="60",
                ),
                rasterio.open(source) as ds,
            ):
                xx, yy = positions(ds.crs)
                cols, rr = (~ds.transform) * (np.array(xx), np.array(yy))
                cols = cols.astype(int)
                rr = rr.astype(int)
                win = Window(cols.min(), rr.min(), np.ptp(cols) + 1, np.ptp(rr) + 1)
                values = ds.read(bands, window=win)[:, rr - rr.min(), cols - cols.min()]
                assert np.all(values != ds.nodata) and (
                    annual or np.all((values >= 0) & (values <= 100))
                ), (label, np.unique(values))
                np.save(target, values)
        rows.append(
            {"basin": name, "layer": label, "source": str(url), "digest": sha(target)}
        )
        return np.load(target)

    cover = []
    for year in ["ever", 1994, 1997, 1999, 2024]:
        if year == "ever":
            data = p.forest
        else:
            path = annual / str(year) / f"Annual_NLCD_LndCov_{year}_CU_C1V1.tif"
            data = read("nlcd" + str(year), path, path, [1], True)[0]
        forest = np.isin(data, [41, 42, 43])
        for k, m in [
            ("all", p.pct.ge(0)),
            ("any", p.pct.gt(0)),
            ("major", p.major),
            ("dominant", p.pct.gt(50)),
            *[(str(k), p.unit.eq(k)) for k in sorted(share.index)],
        ]:
            if m.sum():
                cover.append(
                    {
                        "basin": name,
                        "year": year,
                        "group": k,
                        "pixels": sum(m),
                        "forest_pixels": sum(forest & m),
                        "forest_pct": 100 * forest[m].mean(),
                        "share_of_forest_pct": 100 * sum(forest & m) / sum(forest),
                        "forest_ha": sum(forest & m) * pixel_area / 10000,
                        "bare": sum(m & (data == 31)),
                    }
                )
    put(pd.DataFrame(cover), work / "results" / f"{name.lower()}_nlcd.csv")
    # WCS 1.0.0 DescribeCoverage native 30 m display grid. Expand out to cell edges.
    xx, yy = positions(rasterio.crs.CRS.from_epsg(3857))

    def edges(vals, origin):
        return tuple(
            origin + 30 * f((v - origin) / 30)
            for f, v in [(math.floor, min(vals)), (math.ceil, max(vals))]
        )

    west, e = edges(xx, -14497452.099297844)
    south, n = edges(yy, 6960327.266433059)
    url = (
        TCC
        + f"&bbox={west},{south},{e},{n}&width={round((e - west) / 30)}&height={round((n - south) / 30)}"
    )
    fn = cache / "tcc.tif"
    if not fn.exists():
        subprocess.run(
            ["curl", "--retry", "3", "--max-time", "120", "-fsSL", url, "-o", fn],
            check=True,
        )
    p["mrlc"] = read("TCC", url, fn, [1])[0]
    for year in years:
        url = RAP.format(year)
        p["shrub" + str(year)], p["tree" + str(year)] = read(
            "rap" + str(year), url, url, [5, 6]
        )
        print(name, year, p["tree" + str(year)].mean(), flush=True)
    h = h.join(p.groupby("hill").mean().loc[:, "mrlc":])
    h["basin"] = name
    h["tree_history"] = h[["tree" + str(y) for y in years[1:]]].mean(axis=1)
    h["shrub_history"] = h[["shrub" + str(y) for y in years[1:]]].mean(axis=1)
    put(h.reset_index(), work / "results" / f"{name.lower()}_cover.csv")
    put(pd.DataFrame(rows), work / "results" / f"{name.lower()}_sources.csv")


if __name__ == "__main__":
    screen(sys.argv[1], *map(Path, sys.argv[2:]))
