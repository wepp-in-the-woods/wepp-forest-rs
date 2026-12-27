"""Retain the timing of water use and export changes over the full annual sample."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from planes import ARMS, BASINS, COUNTS


def summarize(work, out):
    results = {}
    fluxes = [
        "precip",
        "liquid",
        "demand",
        "uptake",
        "deep_uptake",
        "et",
        "seepage",
        "surface",
        "lateral",
        "base",
        "delivery",
    ]
    ref = pd.read_csv(out / "annual.csv").set_index(["basin", "mode", "arm", "n"])
    for b in BASINS:
        last = 2002 if b == "cedar" else 2025
        for m in "DS":
            for arm in ARMS:
                for n in COUNTS:
                    x = pd.read_parquet(work / b / f"{m}-{arm}-{n}/day.parquet").loc[
                        "1982" : str(last)
                    ]
                    means = x[fluxes].groupby(x.index.month).sum() / (last - 1981)
                    end = x[x.index.is_month_end]
                    means[["end_stock", "end_deep", "end_swe"]] = (
                        end[["storage", "deep", "swe"]].groupby(end.index.month).mean()
                    )
                    key = (b, m, arm, n)
                    for f in ["delivery", "et", "uptake", "liquid"]:
                        np.testing.assert_allclose(
                            means[f].sum(), ref.loc[key, f], rtol=1e-8
                        )
                    results[key] = means
    pd.concat(results, names=["basin", "mode", "arm", "n", "month"]).to_csv(
        out / "months.csv", float_format="%.10g"
    )


if __name__ == "__main__":
    summarize(*map(Path, sys.argv[1:]))
