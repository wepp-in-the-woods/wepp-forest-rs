"""Compare the crossed January storm histories with model-matched controls."""

import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from inspect_planes import audit, load
from swap import COUNTS


def one(task):
    work, n, h = task
    folder = work / "mapped" / f"{n}-{h}"
    reference = work / "0.5-8/blackwood" / f"D-room-{n}"
    label = {"basin": "blackwood", "hill": 1, "mode": "D", "soil_cells": n}
    x, events, _, meta = load(folder, label, work)
    summary = audit(folder, n, 8, 0.5, "D")
    base = pd.read_parquet(reference / "summary.parquet")
    pd.testing.assert_frame_equal(
        base.loc[:"1996"], x.loc[:"1996"], check_freq=False, check_exact=True
    )
    if n == h:
        pd.testing.assert_frame_equal(base, x, check_freq=False, check_exact=True)
    stocks = folder / "stocks"
    a = np.loadtxt(stocks).reshape(n, 6, 2)
    with (folder / "1.err").open("rb") as f:
        actual = np.array(
            [float(row.split(b",")[1]) for row in f if row.startswith(b"SWAP,")]
        )
    np.testing.assert_allclose(
        (a[:, :, 1] - a[:, :, 0]).sum(axis=1),
        actual,
        rtol=0,
        atol=6 * np.finfo(float).eps,
    )
    event = events["1997-01-01"]
    flux = event.sum(axis=0)
    np.testing.assert_allclose(
        flux,
        x.loc["1997-01-01", ["surface", "lateral"]],
        rtol=5 * np.finfo(np.float32).eps,
        atol=24e-6 / 12800,
    )
    return {
        "grid_m": 80 / n,
        "prior_grid_m": 80 / h,
        "opening_mm": a[:, :, 1].sum(axis=1).mean() * 1000,
        "applied_mm": actual.mean() * 1000,
        "surface_mm": flux[0],
        "peak_mm_h": event[:, 0].max(),
        "side_mm": flux[1],
        "closing_mm": x.loc["1997-01-01", "soil"],
        "stocks_sha256": hashlib.sha256(stocks.read_bytes()).hexdigest(),
        **meta,
        **summary,
    }


if __name__ == "__main__":
    work = Path(sys.argv[1])
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(one, product([work], COUNTS, COUNTS)))
    pd.DataFrame(rows).to_csv(work / "swap.csv", index=False, float_format="%.12g")
