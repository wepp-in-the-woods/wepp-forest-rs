"""Apply the unchanged reporting partitions to each live calculation."""

import sys
from fractions import Fraction
from pathlib import Path

import numpy as np
import pandas as pd
from prepare import GROUP, PROFILES, U3, path

# isort: split
from overlap import shares
from regroup import windows
from results import read


def check(root, clock, b, h):
    dates = pd.date_range("1980-01-01", "2003-12-31" if b == "cedar" else "2025-12-31")
    frame = (
        path(root / clock, "localpanel", b, h, "D")
        / f"hills/{h}/interchange/H.wat.parquet"
    )
    records = read(
        frame,
        ["Area", "Ep", "Es", "Er", "SoilWaterTotal", "frozwt", "Snow-Water"],
        dates,
    )
    area = records["Area"][0].astype(float)
    n = len(area)
    et = sum(records[k].astype(float) for k in ["Ep", "Es", "Er"])
    if h == 1:
        assert n == 80
        layouts = {
            k: np.load(GROUP / f"layouts/{b}/D/{k}.npy")
            for k in [1, 2, 4, 10, 20, 40, "unequal"]
        }
    else:
        terrain = pd.read_csv(U3.parent / "d6_group/terrain.csv")
        tests = terrain[(terrain.basin == b) & (terrain.hill == h)]
        assert (tests.cells == n).all() and (area == area[0]).all()
        layouts = {
            k: shares([Fraction(i, n) for i in range(n + 1)], k) for k in tests.groups
        }
    result = []
    for name, weights in layouts.items():
        assert (weights.sum(axis=0) == 1).all()

        def difference(value, weights=weights):
            volume = value * area / 1000.0
            before = volume.sum(axis=1)
            after = np.einsum("ij,kj->ik", volume, weights).sum(axis=1)
            gap = np.abs(after - before)
            assert (
                gap <= (n + len(weights) + 2) * np.finfo(float).eps * np.abs(before)
            ).all()
            return gap.max(), before, after

        err, old, new = difference(et)
        stock = max(
            difference(records[k])[0]
            for k in ["SoilWaterTotal", "frozwt", "Snow-Water"]
        )
        a, c = [windows(pd.Series(v, index=dates), b) for v in [old, new]]
        assert (abs(c - a) <= 0.001 * abs(a)).all()
        result.append(
            {
                "clock": clock,
                "basin": b,
                "hill": h,
                "groups": name,
                "windows": len(a),
                "et_m3": err,
                "stock_m3": stock,
                "et_pct": np.divide(
                    100 * abs(c - a), abs(a), out=np.zeros_like(a), where=a != 0
                ).max(),
            }
        )
    return result


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    rows = [
        r
        for clock in ("original", "fixed")
        for b, h in PROFILES
        for r in check(root, clock, b, h)
    ]
    assert len(rows) == 2 * (14 + 18)
    pd.DataFrame(rows).to_csv(root / "layouts.csv", index=False, float_format="%.12g")
