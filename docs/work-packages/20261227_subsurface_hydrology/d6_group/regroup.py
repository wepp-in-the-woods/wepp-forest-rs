"""Check ET, soil stocks and outlet timing for byte-identical physical inputs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from reduce import HERE, PANEL, compare, measure, save, trial
from results import read


def windows(et, b):
    spans = [et.sum(), et.loc["1982" : ("2002" if b == "cedar" else "2025")].sum()]
    return np.r_[
        spans,
        et.groupby(et.index.year).sum(),
        et[et.index.month.isin([7, 8, 9])].groupby(lambda t: t.year).sum(),
    ]


def regroup(w, b, m):
    p = trial(w, "localplane", b, 1, m)
    # The old loader keys its area check by field number. Plane 1 is synthetic.
    saved = PANEL.at[(b, 1), "area_m2"]
    try:
        PANEL.at[(b, 1), "area_m2"] = 80 * 160
        _, stats, x, cycles = measure((w, "localplane", b, 1, m, "plane"))
    finally:
        PANEL.at[(b, 1), "area_m2"] = saved
    assert stats["columns"] == 80
    a = read(
        p / "hills/1/interchange/H.wat.parquet",
        ["Area", "Ep", "Es", "Er", "SoilWaterTotal", "frozwt", "Snow-Water"],
        x.index,
    )
    area = a["Area"][0].astype(float)
    assert (area == 160).all()
    et = sum(a[k].astype(float) for k in ["Ep", "Es", "Er"])
    ref = windows(x.et, b)
    checks = []
    for k in [1, 2, 4, 10, 20, 40, "unequal"]:
        shares = np.load(w / "layouts" / b / m / f"{k}.npy")
        assert (shares.sum(axis=0) == 1).all()

        def mean(v, shares=shares):
            return np.einsum("ij,kj->ik", v, shares * area).sum(axis=1) / area.sum()

        totals = windows(pd.Series(mean(et), index=x.index), b)
        err = abs(totals - ref)
        assert (err <= 0.001 * abs(ref)).all()
        stock = max(
            abs(mean(a[v]) - x[key]).max()
            for v, key in [
                ("SoilWaterTotal", "stock"),
                ("frozwt", "ice"),
                ("Snow-Water", "swe"),
            ]
        )
        assert stock <= 80 * np.finfo(float).eps * max(
            x.stock.max(), x.swe.max(), x.ice.max()
        )
        pct = np.divide(100 * err, abs(ref), out=np.zeros_like(err), where=ref != 0)
        checks.append(
            {
                "basin": b,
                "mode": m,
                "layout": k,
                "windows": len(err),
                "full_mm": totals[0],
                "eval_mm": totals[1],
                "et_worst_mm": err.max(),
                "et_worst_pct": pct.max(),
                "stock_worst_mm": stock,
            }
        )
    return stats, x, cycles, checks


def main(w):
    annual = []
    cycles = []
    checks = []
    diffs = []
    for b in ["blackwood", "cedar"]:
        for m in "DS":
            stats, x, c, rows = regroup(w, b, m)
            annual.append(stats)
            if len(c):
                cycles.append(c)
            checks.extend(rows)
            if m == "D":
                ref = x
            else:
                diffs.append(compare(x, ref).assign(basin=b))
    assert len(checks) == 28
    save(pd.DataFrame(checks), HERE / "regroup.csv")
    save(pd.DataFrame(annual), HERE / "plane.csv")
    save(pd.concat(cycles), HERE / "plane_cycles.csv")
    save(pd.concat(diffs), HERE / "plane_changes.csv")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
