"""Read S12 extracts, spatial grids and USGS records. All snow stocks are in mm."""

import argparse
import gzip
import json
import tarfile
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio as rio
from rasterio.warp import transform
from stocks import AREA, DATES, HERE, MODES

ASO = HERE.parents[3] / "tests/fixtures/blackwood_snow/aso"
DAY = pd.Timedelta(days=1)
FLIGHTS = {
    "Mar10-11": ("2022-03-10", "2022-03-11"),
    "Apr8-9": ("2022-04-08", "2022-04-09"),
    "May14": ("2022-05-14", "2022-05-14"),
}
STORMS = ["2017-01-07", "2018-04-06"]


def planes(root):
    h = (
        pd.read_parquet(root / "watershed/hillslopes.parquet")
        .set_index("topaz_id")
        .wepp_id
    )
    c = (
        pd.read_parquet(root / "watershed/channels.parquet")
        .set_index("topaz_id")
        .wepp_id
    )
    with rio.open(root / "dem/wbt/bound.tif") as z:
        mask = z.read(1) == 1

        def sample(path):
            with rio.open(root / path) as src:
                assert (src.crs, src.transform, src.shape) == (
                    z.crs,
                    z.transform,
                    z.shape,
                )
                return src.read(1)

        top = sample("dem/wbt/subwta.tif")
        cell = z.index(
            *[a[0] for a in transform("EPSG:4326", z.crs, [-120.186889], [39.111167])]
        )
        assert mask[cell] and c.at[top[cell]] == 875 and top[cell] == 434
        i, j = cell
        assert {h.at[top[i - 1, j]], h.at[top[i + 1, j]]} == {81, 82}
        ofe = sample("watershed/mofe.tif")[mask]
        elev = sample("dem/dem.tif")[mask]
        hill = h.reindex(top[mask]).fillna(0).astype(int)
        assert (np.isin(top[mask], c.index) == (ofe == 0)).all()
        keys = pd.MultiIndex.from_arrays([hill, ofe])
        lookup = pd.MultiIndex.from_frame(AREA[["hill", "ofe"]])
        slots = lookup.get_indexer(keys)
        assert np.array_equal(slots >= 0, ofe > 0)
        assert np.array_equal(np.unique(slots[ofe > 0]), np.arange(len(AREA)))
        xy = rio.transform.xy(z.transform, *np.where(mask))
        return slots, hill.to_numpy(), elev, xy, z.crs


def snodas(path, day, lon, lat):
    with tarfile.open(path) as src:

        def raw(suffix):
            (name,) = [n for n in src.getnames() if "1034" in n and n.endswith(suffix)]
            return gzip.decompress(src.extractfile(name).read())

        hdr = dict(
            line.split(": ", 1)
            for line in raw(".txt.gz").decode().splitlines()
            if ": " in line
        )
        assert [int(hdr["Start " + k]) for k in ("year", "month", "day", "hour")] == [
            day.year,
            day.month,
            day.day,
            6,
        ]
        v = np.frombuffer(raw(".dat.gz"), dtype=">i2").reshape(
            int(hdr["Number of rows"]), int(hdr["Number of columns"])
        )
        col = np.floor(
            (lon - float(hdr["Minimum x-axis coordinate"]))
            / float(hdr["X-axis resolution"])
        ).astype(int)
        row = np.floor(
            (float(hdr["Maximum y-axis coordinate"]) - lat)
            / float(hdr["Y-axis resolution"])
        ).astype(int)
        assert (v[row, col] >= 0).all()
        return v[row, col].astype(float)


def gauge(inputs):
    for start in STORMS:
        obj = json.loads((inputs / f"USGS_{start}.json").read_text())
        # Fetch a fourth civil day to close the three fixed-clock days.
        index = pd.date_range(start, periods=3 * 96 + 1, freq="15min", tz="UTC-08:00")
        for series in obj["value"]["timeSeries"]:
            k = series["variable"]["variableCode"][0]["value"]
            z = pd.DataFrame(series["values"][0]["value"])
            z.index = pd.to_datetime(z.dateTime, utc=True)
            z = z.loc[index]
            value = z.value.astype(float)
            assert value.ne(series["variable"]["noDataValue"]).all()
            if k != "00060":
                continue
            for t in value.iloc[:-1].loc[lambda a: a == a.max()].index:
                yield {
                    "start": start,
                    "local": z.at[t, "dateTime"],
                    "fixed": t.tz_convert("UTC-08:00").isoformat(),
                    "peak_cfs": value[t],
                    "flags": ",".join(z.at[t, "qualifiers"]),
                    "three_day_mean_m3_s": np.trapezoid(value.to_numpy())
                    / (3 * 96)
                    * 0.3048**3,
                }


def balances(archive):
    # Physical volumes use all hills and the S12 area, independent of raster coverage.
    q = pd.read_csv(
        HERE.parents[1] / "20261223_blackwood_diagnosis/calibrated/daily.csv",
        index_col="date",
        parse_dates=True,
    )
    for k in MODES:
        a = pd.read_csv(archive / f"{k}.csv", index_col="date", parse_dates=True)
        for start, end in [
            ("2021-10-01", "2022-03-11"),
            ("2022-03-12", "2022-04-09"),
            ("2022-04-10", "2022-05-14"),
            ("2022-04-01", "2022-07-31"),
        ]:
            z = a.loc[start:end]
            prev = a.loc[pd.Timestamp(start) - DAY]
            d = z.iloc[-1] - prev
            sums = z.sum()
            flux = q.loc[z.index].sum() * 86400 * 1000 / AREA.area_m2.sum()
            yield {
                "mode": k,
                "start": start,
                "end": end,
                "opening_swe": prev.swe,
                "precip": sums.precip,
                "liquid": sums.liquid,
                "closing_swe": z.swe.iloc[-1],
                "snow_residual": sums.precip - sums.liquid - d.swe,
                "d_soil": d.soil,
                "et": sums.et,
                "deep": sums.deep,
                "surface": sums.surface,
                "lateral": sums.lateral,
                "unassigned": sums.liquid
                - d.soil
                - sums.et
                - sums.deep
                - sums.surface
                - sums.lateral,
                "base": sums.base,
                "net_route": flux[k] - sums.delivery,
                "outlet": flux[k],
                "gauge": flux.obs,
            }


def compare(root, archive, inputs, out):
    out.mkdir(exist_ok=True, parents=True)
    models = np.load(inputs / "stocks.npz")
    assert np.array_equal(models["dates"], DATES.strftime("%Y-%m-%d"))
    depth_models = np.load(inputs / "depth.npz")
    rows, coverage = grid_rows(root, inputs, models, depth_models, MODES)
    for name, results in [
        ("balance", list(balances(archive))),
        ("comparison", rows),
        ("coverage", coverage),
        ("peaks", list(gauge(inputs))),
    ]:
        pd.DataFrame(results).to_csv(
            out / f"{name}.csv", index=False, float_format="%.10g"
        )


def grid_rows(root, inputs, models, depth_models, modes):
    """Sample the same terrain and flight footprints for any matched run pair."""
    slots, hill, elev, xy, crs = planes(root)
    lon, lat = map(np.asarray, transform(crs, "EPSG:4326", *xy))
    rows, coverage = [], []

    def record(source, first, last, grid, closes, depth=None):
        valid = np.isfinite(grid)
        shared = valid & (slots >= 0)
        if depth is not None:
            shared &= np.isfinite(depth)
        assert (grid[valid] >= 0).all()
        coverage.append(
            {
                "source": source,
                "start": first,
                "end": last,
                "valid": valid.sum(),
                "mean_mm": grid[valid].mean(),
                "valid_volume_m3": grid[valid].sum() * 30**2 / 1000,
                "valid_depth_cells": np.isfinite(depth).sum()
                if depth is not None
                else None,
                "shared": shared.sum(),
                "shared_mm": grid[shared].mean(),
            }
        )
        # Fixed descriptive bands span the lower and upper station elevations.
        bands = {
            "all": shared,
            "below_2100": shared & (elev < 2100),
            "2100_to_2300": shared & (elev >= 2100) & (elev < 2300),
            "above_or_at_2300": shared & (elev >= 2300),
        }
        if source == "ASO":
            bands.update({f"H{h}": shared & (hill == h) for h in [195, 149, 210, 417]})
        for name, keep in bands.items():
            for date in closes:
                row = {
                    "source": source,
                    "start": first,
                    "end": last,
                    "close": date.date(),
                    "group": name,
                    "cells": keep.sum(),
                    "grid_mm": grid[keep].mean(),
                    "grid_positive_pct": 100 * (grid[keep] > 0).mean(),
                }
                for k in modes:
                    values = models[k][DATES.get_loc(date), slots[keep]]
                    row[k] = values.mean()
                    row[k + "_minus_grid"] = values.mean() - row["grid_mm"]
                    row[k + "_positive_pct"] = 100 * (values > 0).mean()
                if depth is not None:
                    row["grid_depth_m"] = depth[keep].mean()
                    for k in [m for m in modes if m in depth_models]:
                        row[k + "_depth_m"] = depth_models[k][
                            DATES.get_loc(date), slots[keep]
                        ].mean()
                rows.append(row)

    def sample(tag, kind):
        with rio.open(ASO / f"ASO_Truckee_Mosaic_2022{tag}_{kind}_50m.tif") as a:
            # May lacks the band descriptions. The survey reports give both in metres.
            label = "SWE" if kind == "swe" else "Depth"
            assert a.crs == crs and a.descriptions[0] == (
                None if tag == "May14" else f"ASO {label} [m]"
            )
            v = a.read(1, masked=True).astype(float).filled(np.nan)
            return v[rio.transform.rowcol(a.transform, *xy)]

    masks = []
    for tag, (first, last) in FLIGHTS.items():
        grid = sample(tag, "swe") * 1000
        depth = sample(tag, "snowdepth")
        masks.append(np.isfinite(grid) & np.isfinite(depth))
        record(
            "ASO",
            first,
            last,
            grid,
            pd.date_range(pd.Timestamp(first) - DAY, last),
            depth,
        )
    assert all(np.array_equal(m, masks[0]) for m in masks)
    for start in STORMS:
        for day in pd.date_range(start, periods=5):
            grid = snodas(inputs / f"SNODAS_{day:%Y%m%d}.tar", day, lon, lat)
            record("SNODAS", day.date(), day.date(), grid, [day - 2 * DAY, day - DAY])
    return rows, coverage


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("project", type=Path)
    p.add_argument("archive", type=Path)
    p.add_argument("inputs", type=Path)
    p.add_argument("out", type=Path)
    args = p.parse_args()
    compare(args.project, args.archive, args.inputs, args.out)
