"""ASO paired cells on the existing S13 hillslope footprint, including zero snow."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio as rio
from extract import ARMS, IDS
from stage import BLACK

sys.path.insert(0, str(BLACK / "spatial"))
from compare import AREA, ASO, DATES, FLIGHTS, planes


def sample(terrain, work, out):
    slots, hills, _, xy, crs = planes(terrain)
    selected = AREA.hill.isin(IDS["blackwood"]).to_numpy()
    by_plane = np.full(len(selected), -1, int)
    by_plane[selected] = np.arange(selected.sum())
    rows = []
    for tag, (start, stop) in FLIGHTS.items():

        def grid(kind, tag=tag):
            with rio.open(ASO / f"ASO_Truckee_Mosaic_2022{tag}_{kind}_50m.tif") as f:
                assert f.crs == crs
                return (
                    f.read(1, masked=True)
                    .astype(float)
                    .filled(np.nan)[rio.transform.rowcol(f.transform, *xy)]
                )

        swe, depth = grid("swe") * 1000, grid("snowdepth")
        valid = np.isfinite(swe) & np.isfinite(depth) & (slots >= 0)
        assert valid.sum() == 29393
        keep = valid & np.isin(hills, IDS["blackwood"])
        index = by_plane[slots[keep]]
        assert (index >= 0).all()
        for mode in ["D", "S"]:
            for arm in ARMS:
                name = work / "daily/blackwood" / f"{mode}-{arm}" / "states.npz"
                with np.load(name) as model:
                    assert model["swe"].shape == (len(DATES), selected.sum())
                    for d in pd.date_range(
                        pd.Timestamp(start) - pd.Timedelta(days=1), stop
                    ):
                        j = DATES.get_loc(d)
                        sim = model["swe"][j, index]
                        snow = model["depth"][j, index]
                        rows.append(
                            {
                                "flight": stop,
                                "close": d.date(),
                                "mode": mode,
                                "arm": arm,
                                "cells": len(index),
                                "observed_mm": swe[keep].mean(),
                                "sim_mm": sim.mean(),
                                "mae_mm": abs(sim - swe[keep]).mean(),
                                "observed_depth_m": depth[keep].mean(),
                                "sim_depth_m": snow.mean(),
                                "mae_depth_m": abs(snow - depth[keep]).mean(),
                            }
                        )
    pd.DataFrame(rows).to_csv(out / "flights.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    sample(*map(Path, sys.argv[1:]))
