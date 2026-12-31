"""Reduce archived-format passes and layer observations to daily depth budgets."""

import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

PACKAGE = Path(__file__).resolve().parents[1]
MAPS = pd.read_csv(PACKAGE / "contacts/prepared.csv")
ARMS = ["D-prepared", "D-source", "S-prepared", "S-source"]


def read(path, cols, dates):
    frame = pq.ParquetFile(path).read(
        columns=["year", "julian", *cols], use_threads=False
    )
    d = {
        k: v.to_numpy().reshape(len(dates), -1)
        for k, v in zip(frame.column_names, frame.columns, strict=True)
    }
    assert (d.pop("year") == dates.year.to_numpy()[:, None]).all()
    assert (d.pop("julian") == dates.day_of_year.to_numpy()[:, None]).all()
    return d


def hill(task):
    work, b, arm, h = task
    home = work / b / arm
    folder = home / f"hills/{h}/interchange"
    dates = pd.date_range("1980-01-01", "2003-12-31" if b == "cedar" else "2025-12-31")
    w = read(
        folder / "H.wat.parquet",
        [
            "OFE",
            "Area",
            "SoilWaterTotal",
            "ProfileWPStore",
            "Ep",
            "Es",
            "Er",
            "RM",
            "Dp",
            "Snow-Water",
        ],
        dates,
    )
    p = read(folder / "H.pass.parquet", ["runvol", "sbrunv", "gwbfv"], dates)
    weight = w["Area"][0]
    assert (w["Area"] == weight).all()
    n = len(weight)
    assert (w["OFE"] == np.arange(n) + 1).all()
    profiles = MAPS[(MAPS.basin == b) & (MAPS.hill == h)].sort_values("ofe")
    np.testing.assert_allclose(weight, profiles.area, rtol=1e-8)
    meta = profiles.mapping.to_list()
    rows = [[] for i in range(n)]
    with (home / f"{h}.err").open("rb") as f:
        for line in f:
            if line.startswith(b"ROOT,"):
                rows[int(line.split(b",", 4)[3]) - 1].append(line[5:])
    x = pd.DataFrame(index=dates)
    audit = []
    for i, lines in enumerate(rows):
        data = np.loadtxt(lines, delimiter=",")
        assert (data[:, 0] == dates.year).all() and (
            data[:, 1] == dates.day_of_year
        ).all()
        assert (data[:, 2] == i + 1).all()
        rdmax, root = data[:, 4:6].T * 1000
        demand = np.maximum(0.0, data[:, 7] - data[:, 8]) * 1000
        used = (data[:, 9] - data[:, 8] + data[:, 10]) * 1000
        layers = data[:, 12:].reshape(len(data), -1, 7) * 1000
        dz, pre, liquid, ice, fc, _threshold, limit = np.moveaxis(layers, -1, 0)
        bottom = dz[0].cumsum().round()
        assert (dz == dz[0]).all()
        stock = liquid + ice
        draw = pre - liquid
        assert draw.min() >= 0
        gap = abs(
            stock.sum(axis=1) + w["ProfileWPStore"][:, i] - w["SoilWaterTotal"][:, i]
        ).max()
        debit = abs(draw.sum(axis=1) - used).max()
        # Allow for the precision of formatted depths and REAL stock updates.
        assert gap < 0.001 and debit < 0.001, (home, h, gap, debit)
        audit.append(
            {
                "basin": b,
                "case": arm,
                "hill": h,
                "ofe": i + 1,
                "mapping": meta[i],
                "area_m2": weight[i],
                "depth_mm": bottom[-1],
                "rdmax_min": rdmax.min(),
                "rdmax_max": rdmax.max(),
                "root_min": root.min(),
                "root_max": root.max(),
                "summer_root_median": np.median(root[dates.month.isin([7, 8, 9])]),
                "stock_gap_mm": gap,
                "draw_gap_mm": debit,
                "pass_sha256": hashlib.sha256(
                    (folder.parent / f"H{h}.hbp").read_bytes()
                ).hexdigest(),
            }
        )
        # The cell faces at 600 and 1400 mm align with every panel profile that reaches them.
        deep = (bottom > 600) & (bottom <= 1400)
        daily = pd.DataFrame(
            {
                "storage": stock.sum(axis=1),
                "deep": stock[:, deep].sum(axis=1),
                "deep_ice": ice[:, deep].sum(axis=1),
                "uptake": draw.sum(axis=1),
                "deep_uptake": draw[:, deep].sum(axis=1),
                "demand": demand,
            },
            index=dates,
        )
        # Increment of the SWU target over the rooted part of this interval.
        active = root > 600
        target = np.zeros(len(root))
        lower = np.minimum(1400, root[active])
        target[active] = (
            demand[active]
            * (
                np.exp(-3.065 * 600 / root[active])
                - np.exp(-3.065 * lower / root[active])
            )
            / 0.953346
        )
        daily["deep_target"] = target
        daily["deep_capacity"] = limit[:, deep].sum(axis=1)
        daily["deep_fc"] = fc[:, deep].sum(axis=1)
        x = x.add(daily * weight[i], fill_value=0)
        if b == "cedar" and h == 1:
            for j, z in enumerate(bottom.astype(int)):
                for key, metric in (("w", stock), ("u", draw), ("ice", ice)):
                    x[f"{key}{z}"] = metric[:, j] * weight[i]
            assert np.allclose(root, 1600, atol=0.001)
    for name, k in [("liquid", "RM"), ("seepage", "Dp"), ("swe", "Snow-Water")]:
        x[name] = (w[k] * weight).sum(axis=1)
    x["et"] = ((w["Ep"] + w["Es"] + w["Er"]) * weight).sum(axis=1)
    for name, k in [("surface", "runvol"), ("lateral", "sbrunv"), ("base", "gwbfv")]:
        x[name] = 1000 * p[k][:, 0]
    x["delivery"] = x.surface + x.lateral + x.base
    x /= weight.sum()
    x.to_parquet(home / f"{h}.parquet")
    pd.DataFrame(audit).to_csv(home / f"{h}.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    work = Path(sys.argv[1])
    jobs = [
        (work, b, arm, h)
        for b, h in MAPS.groupby(["basin", "hill"]).groups
        for arm in ARMS
    ]
    with ProcessPoolExecutor(int(sys.argv[2])) as pool:
        list(pool.map(hill, jobs))
