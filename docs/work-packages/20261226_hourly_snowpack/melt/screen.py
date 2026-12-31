"""Summarize shared forcing, mapped cover, and Cedar discharge timing. No model runs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
YEARS = range(1995, 2004)
KEY = ["hill", "ofe"]


def terrain(cache, basin):
    grid = pd.read_parquet(cache / f"{basin}.parquet")
    df = pd.read_csv(cache / f"{basin}-ofe.csv").set_index(KEY)
    assert grid.groupby(KEY).size().index.equals(df.index)
    tcc = pd.read_parquet(cache / f"{basin}-tcc.parquet").tcc
    assert tcc.index.equals(grid.index) and tcc.notna().all()
    annual = []
    weighted = 0
    for yr in [*YEARS, 2021, 2022]:
        rap = pd.read_parquet(cache / f"{basin}-{yr}.parquet")
        assert rap.index.equals(grid.index)
        total = rap.tree + rap.shrub
        annual.append(
            {
                "basin": basin,
                "year": yr,
                "cells": len(grid),
                "tree_pct": rap.tree.mean(),
                "shrub_pct": rap.shrub.mean(),
                "sum_pct": total.mean(),
                "gt100_cells": (total > 100).sum(),
            }
        )
        if yr in YEARS:
            by_ofe = grid.assign(woody=total).groupby(KEY).woody.mean()
            weighted += (df.area * df[f"pack{yr}"]).dot(by_ofe)
            if yr == 2002:
                snow = df.area * (df.swe_0413 > 0)
                april = np.average(by_ofe, weights=snow)
    data = {
        "basin": basin,
        "hills": df.index.get_level_values("hill").nunique(),
        "ofes": len(df),
        "area_m2": df.area.sum(),
        "mean_cover_pct": np.average(df.cover, weights=df.area),
        "low_cover_pct": np.average(df.cmin, weights=df.area),
        "high_cover_pct": np.average(df.cmax, weights=df.area),
        "rap_pct": np.mean([r["sum_pct"] for r in annual if r["year"] in YEARS]),
        "rap_snow_pct": weighted / df.area.dot(df.snowdays),
        "rap_apr13_snow_pct": april,
        "tcc_pct": tcc.mean(),
        "tcc_nonzero_pct": tcc[tcc > 0].mean(),
        "tcc_zeros": (tcc == 0).sum(),
        "max_daily_water_gap_mm": df.balance.max(),
        "rain_on_open_snow_mm": df.area.dot(df.rain) / df.area.sum(),
    }
    for name, col in [
        ("wind_ms", "wind"),
        ("dew_c", "dew"),
        ("mid_c", "temp"),
        ("solar_mj_m2", "solar"),
    ]:
        data[name] = df.area.dot(df[col]) / df.area.dot(df.rain)
    return annual, data


def centroid(q):
    assert q.notna().all()
    return np.average(np.arange(len(q)), weights=q)


def flow(root):
    obs = pd.read_csv(
        HERE.parent / "n5/cedar.csv", index_col="date", parse_dates=True
    ).obs
    for name in ("D-legacy", "D-both", "S-legacy", "S-both"):
        d = pd.read_parquet(root / "cedar" / name / "all.parquet")
        d["obs"] = obs
        d["soil_change"] = d.soil.diff()
        d["swe_change"] = d.swe.diff()
        for y in range(1995, 2003):
            for label, start, end in [
                ("autumn", f"{y}-10-01", f"{y}-11-30"),
                ("december", f"{y}-12-01", f"{y}-12-31"),
                ("winter_spring", f"{y + 1}-01-01", f"{y + 1}-07-31"),
                ("water_year", f"{y}-10-01", f"{y + 1}-09-30"),
            ]:
                if end > "2003-09-29":
                    continue
                a = d.loc[start:end]
                assert a.index.equals(pd.date_range(start, end))
                yield dict(
                    model=name,
                    water_year=y + 1,
                    window=label,
                    n=len(a),
                    obs_m3s=a.obs.mean(),
                    sim_m3s=a.q.mean(),
                    lag_days=centroid(a.q) - centroid(a.obs),
                    **{
                        c + "_mm": a[c].sum()
                        for c in [
                            "precip",
                            "snow",
                            "liquid",
                            "swe_change",
                            "soil_change",
                            "surface",
                            "lateral",
                            "base",
                            "deep",
                            "et",
                        ]
                    },
                )


def main(root, cache, out):
    annual = []
    controls = []
    for m in ["cedar", "blackwood"]:
        series, stats = terrain(cache, m)
        annual.extend(series)
        controls.append(stats)
    for name, rows in [("rap", annual), ("controls", controls), ("cedar", flow(root))]:
        pd.DataFrame(rows).to_csv(
            out / (name + ".csv"), float_format="%.10g", index=False
        )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
