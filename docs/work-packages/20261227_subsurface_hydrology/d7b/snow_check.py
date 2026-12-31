"""Check three ASO flights and all station proxies. Diagnostic depth on a fixed panel."""

import hashlib
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from evaluate import write
from reduce import HERE, calendar, case_path, table
from run_case import HASH, command, simulate
from stocks import AREA, INDEX


def observe(work, root, ids, workers):
    exe = work / "hills"
    assert hashlib.sha256(exe.read_bytes()).hexdigest() == HASH["binaries"]["hills"]
    home = root / "blackwood"
    dst = root / "depth"
    dst.mkdir(exist_ok=True)

    def one(i):
        folder = dst / f"hill{i}"
        if not (folder / f"H{i}.hbp").exists():
            rc = command(
                dst,
                str(i),
                [
                    exe,
                    "hillslopes",
                    folder,
                    home / f"runs/p{i}.run.toml",
                    "--threads",
                    "1",
                ],
            )
            assert rc == 0
        assert (folder / f"H{i}.hbp").read_bytes() == (
            home / f"output/H{i}.hbp"
        ).read_bytes()
        cal = calendar("blackwood")
        for name, cols in [
            ("H.wat", ["Snow-Water", "RM", "Dp"]),
            ("H.pass", ["runvol", "sbrunv", "gwbfv"]),
        ]:
            path = f"interchange/{name}.parquet"
            a, b = [table(p / path, cols, cal) for p in (folder, home / f"hills/{i}")]
            for k in cols:
                np.testing.assert_array_equal(a[k], b[k])
        print("verified", i, flush=True)

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(one, ids))


def compare(work, root, ids, archive):
    from snow import TERRAIN, grid_rows, station_data, stations

    paths = {"D25": case_path(work, "D25"), "Rule": root / "blackwood"}
    s = stations(station_data(paths, root))
    dest = HERE / "blackwood"
    dest.mkdir(exist_ok=True)
    write(dest / "stations.csv", s)
    swe = {
        k: np.load(root / "checks" / label / "swe.npy")
        for k, label in [("D25", "D25"), ("Rule", "blackwood")]
    }
    snap = np.load(paths["D25"] / "survey.npz")
    np.testing.assert_array_equal(swe["D25"], snap["swe"])
    depth = {"D25": snap["depth"], "Rule": np.zeros_like(swe["Rule"])}
    sample = AREA.hill.isin(ids).to_numpy()
    dates = calendar("blackwood")
    for i in ids:
        y, j, o, v = np.loadtxt(
            root / f"depth/{i}.log", delimiter=",", usecols=[1, 2, 3, 5], ndmin=2
        ).T
        t = (
            np.flatnonzero(dates.day_of_year == 1)[y.astype(int) - 1980]
            + j.astype(int)
            - 1
        )
        r = np.flatnonzero(AREA.hill == i)
        z = np.zeros((len(dates), len(r)))
        z[t, o.astype(int) - 1] = v
        depth["Rule"][:, r] = z[INDEX]
    rows, _ = grid_rows(TERRAIN, archive, swe, {}, list(paths))
    # Retain the exact survey mask of S13 for depth, then intersect with
    # the pre-existing panel. Never fill unsampled cells with zero depth.
    import rasterio as rio
    from compare import ASO, FLIGHTS, planes

    slots, _, _, xy, _ = planes(TERRAIN)
    out = []
    for row in rows:
        if row["source"] != "ASO" or row["group"] != "all":
            continue
        tag = next(k for k, (_, last) in FLIGHTS.items() if str(row["end"]) == last)

        def sample_grid(kind, tag=tag):
            with rio.open(ASO / f"ASO_Truckee_Mosaic_2022{tag}_{kind}_50m.tif") as src:
                v = src.read(1, masked=True).astype(float).filled(np.nan)
                return v[rio.transform.rowcol(src.transform, *xy)]

        grid = sample_grid("snowdepth")
        keep = (slots >= 0) & np.isfinite(grid) & np.isfinite(sample_grid("swe"))
        assert keep.sum() == row["cells"]
        keep &= sample[slots]
        idx = dates[INDEX].get_loc(pd.Timestamp(row["close"]))
        out.append(
            {
                "start": row["start"],
                "end": row["end"],
                "close": row["close"],
                "cells": row["cells"],
                "swe_obs": row["grid_mm"],
                "swe_control": row["D25"],
                "swe_rule": row["Rule"],
                "panel_cells": keep.sum(),
                "depth_obs": grid[keep].mean(),
                "depth_control": depth["D25"][idx, slots[keep]].mean(),
                "depth_rule": depth["Rule"][idx, slots[keep]].mean(),
            }
        )
    assert len(out) == 8
    write(dest / "flights.csv", out)


if __name__ == "__main__":
    work, root = [Path(p).resolve() for p in sys.argv[1:3]]
    a = pd.read_csv(case_path(work, "D25") / "audit.csv").set_index("hill").sort_index()
    ids = simulate.subset(a, 36).sort_values("cpu_s", ascending=False).index
    if sys.argv[3] == "observe":
        observe(work, root, ids, int(sys.argv[4]))
    else:
        compare(work, root, ids, Path(sys.argv[3]))
