"""Check daily stocks and plant debits on the replicated source-soil planes."""

import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from planes import ARMS, BASINS, COUNTS, HERE

sys.path.insert(0, str(HERE.parent / "kcb"))
from compare import balances
from extract import read
from summary import events


def reduce_one(job):
    work, b, m, arm, n = job
    key = f"{m}-{arm}-{n}"
    home = work / b / key
    folder = home / "hills/1/interchange"
    last = 2002 if b == "cedar" else 2025
    dates = pd.date_range("1980-01-01", "2003-12-31" if b == "cedar" else "2025-12-31")
    w = read(
        folder / "H.wat.parquet",
        [
            "P",
            "RM",
            "Ep",
            "Er",
            "Es",
            "Q",
            "latqcc",
            "Dp",
            "Snow-Water",
            "frozwt",
            "SoilWaterTotal",
            "ProfileWPStore",
            "Area",
            "OFE",
        ],
        dates,
    )
    assert (w["Area"] == 12800 / n).all() and (w["OFE"] == np.arange(1, n + 1)).all()
    p = read(folder / "H.pass.parquet", ["runvol", "sbrunv", "gwbfv"], dates)
    climate = home / "runs/p1.cli"
    forcing = np.loadtxt(climate, skiprows=15, usecols=(0, 1, 2, 3))
    assert np.array_equal(
        forcing[:, :3], np.stack([dates.day, dates.month, dates.year], axis=1)
    )
    pending = np.zeros_like(w["P"], dtype=float)
    with (home / "1.log").open("rb") as trace:
        y, j, i, tail = np.loadtxt(
            (line[2:] for line in trace if line.startswith(b"N,")),
            delimiter=",",
            usecols=(0, 1, 2, 5),
        ).T
    days = dates.get_indexer(
        pd.to_datetime((y * 1000 + j).astype(int).astype(str), format="%Y%j")
    )
    assert days.min() >= 0
    pending[days, i.astype(int) - 1] = tail * 1000.0
    # WAT records precipitation assigned to this model day. The input file
    # labels a crossing storm by its starting day.
    source = w["P"] + np.diff(pending, axis=0, prepend=0.0)
    climate_gap = abs(source - forcing[:, 3, None]).max()
    # The daily output is rounded to REAL at precipitation and may include
    # portions of two source storms and the rounding of yesterday's carry.
    assert climate_gap < 4 * np.finfo(np.float32).eps * forcing[:, 3].max()
    if b == "cedar" and m == "D" and arm == "room" and n in [1, 2]:
        mask = (dates >= "1999-04-30") & (dates <= "1999-05-06")
        records = []
        for j in np.flatnonzero(mask):
            for k in range(n):
                records.append(
                    {
                        "n": n,
                        "ofe": k + 1,
                        "date": dates[j].date(),
                        "source": forcing[j, 3],
                        "pending_in": pending[j - 1, k],
                        "pending_out": pending[j, k],
                        "assigned": w["P"][j, k],
                        "liquid": w["RM"][j, k],
                        "swe": w["Snow-Water"][j, k],
                        "ice": w["frozwt"][j, k],
                    }
                )
        pd.DataFrame(records).to_csv(
            home / "tails.csv", index=False, float_format="%.10g"
        )
    log = home / "1.err"
    with log.open("rb") as f:
        data = np.loadtxt(
            (line[5:] for line in f if line.startswith(b"ROOT,")), delimiter=","
        ).reshape(len(dates), n, -1)
    assert (data[:, :, 0] == dates.year.to_numpy()[:, None]).all()
    assert (data[:, :, 1] == dates.day_of_year.to_numpy()[:, None]).all()
    assert (data[:, :, 2] == np.arange(1, n + 1)).all()
    assert (data[:, :, 3] == 12800 / n).all()
    assert (data[:, :, 4] == 2).all()
    assert np.allclose(data[:, :, 5], 1.6 if b == "cedar" else 0.97)
    layers = data[:, :, 12:].reshape(len(dates), n, -1, 7)
    dz = layers[0, 0, :, 0]
    assert (layers[:, :, :, 0] == dz).all()
    deep = (dz.cumsum().round(4) > 0.6) & (dz.cumsum().round(4) <= 1.4)
    stocks = (layers[:, :, :, 2] + layers[:, :, :, 3]) * 1000
    draw = (layers[:, :, :, 1] - layers[:, :, :, 2]) * 1000
    used = draw.sum(axis=2)
    gap = abs(used - (data[:, :, 9] - data[:, :, 8] + data[:, :, 10]) * 1000).max()
    err = abs(stocks.sum(axis=2) + w["ProfileWPStore"] - w["SoilWaterTotal"]).max()
    assert gap < 0.001 and err < 0.001 and draw.min() >= 0
    demand = np.maximum(0.0, data[:, :, 7] - data[:, :, 8]) * 1000
    deepwater = stocks[:, :, deep].sum(axis=2)
    deepdraw = draw[:, :, deep].sum(axis=2)
    x = pd.DataFrame(index=dates)
    for f, values in {
        "storage": stocks.sum(axis=2),
        "deep": deepwater,
        "deep_uptake": deepdraw,
        "uptake": used,
        "demand": demand,
        "et": w["Ep"] + w["Er"] + w["Es"],
        "seepage": w["Dp"],
        "liquid": w["RM"],
        "precip": w["P"],
        "swe": w["Snow-Water"],
        "lai": data[:, :, 6],
        "plant_int": data[:, :, 8] * 1000,
    }.items():
        x[f] = values.mean(axis=1)
    for f, col in {"surface": "runvol", "lateral": "sbrunv", "base": "gwbfv"}.items():
        x[f] = p[col][:, 0] * 1000 / 12800
    x["delivery"] = x.surface + x.lateral + x.base
    year = (dates.year >= 1982) & (dates.year <= last)
    summer = year & dates.month.isin([7, 8, 9])
    end = year & (dates.month == 9) & (dates.day == 30)
    ny = last - 1981
    x["tail"] = pending.mean(axis=1)
    x["source"] = source.mean(axis=1)
    x.to_parquet(home / "day.parquet")
    meta = {"basin": b, "mode": m, "arm": arm, "n": n, "length": 80 / n}
    annual = {
        f: x.loc[year, f].sum() / ny
        for f in [
            "precip",
            "liquid",
            "et",
            "uptake",
            "seepage",
            "surface",
            "lateral",
            "base",
            "delivery",
        ]
    }
    annual.update(
        {
            "jas_" + f: x.loc[summer, f].sum() / ny
            for f in ["demand", "uptake", "deep_uptake", "delivery", "plant_int", "et"]
        }
    )
    annual["sept_deep"] = x.loc[end, "deep"].mean()
    annual["jas_lai"] = x.loc[summer, "lai"].mean()
    annual["ds"] = (
        x.loc[str(last) + "-12-31", "storage"] - x.loc["1981-12-31", "storage"]
    ) / ny
    annual["residual"] = (
        annual["liquid"] - annual["et"] - annual["delivery"] - annual["ds"]
    )
    audit = {
        **meta,
        "stock_gap": err,
        "cli_sha256": hashlib.sha256(climate.read_bytes()).hexdigest(),
        "cli_gap": climate_gap,
        "uptake_gap": gap,
        "pass_sha256": hashlib.sha256(
            (home / "hills/1/H1.hbp").read_bytes()
        ).hexdigest(),
        "wat_surface_gap": abs(x.surface - w["Q"][:, -1]).max(),
        "wat_lateral_gap": abs(x.lateral - w["latqcc"][:, -1] / n).max(),
        **(balances(log, b) if m == "D" else {}),
    }
    ev = events(x, b).reset_index().to_dict("records")
    columns = []
    opening = dates == ("1994-10-25" if b == "cedar" else "1996-12-31")
    for j in range(n):
        columns.append(
            {
                **meta,
                "ofe": j + 1,
                "x_m": (j + 0.5) * 80 / n,
                "opening_deep": deepwater[opening, j].item(),
                "sept_deep": deepwater[end, j].mean(),
                "jas_demand": demand[summer, j].sum() / ny,
                "jas_uptake": used[summer, j].sum() / ny,
                "jas_deep": deepdraw[summer, j].sum() / ny,
                "jas_lai": data[summer, j, 6].mean(),
                "jas_interception": data[summer, j, 8].sum() * 1000 / ny,
                "uptake94": used[summer & (dates.year == 1994), j].sum(),
            }
        )
    return {**meta, **annual}, audit, [{**meta, **item} for item in ev], columns


def main(work, out, workers):
    jobs = [
        (work, b, m, arm, n)
        for b in BASINS
        for m in "DS"
        for arm in ARMS
        for n in COUNTS
    ]
    with ProcessPoolExecutor(workers) as pool:
        results = list(pool.map(reduce_one, jobs))
    for i, f in enumerate(["annual", "audit", "events", "cells"]):
        records = [row for r in results for row in ([r[i]] if i < 2 else r[i])]
        pd.DataFrame(records).to_csv(
            out / f"{f}.csv", index=False, float_format="%.10g"
        )
    assert len(results) == 72
    for basin in BASINS:
        assert len({r[1]["cli_sha256"] for r in results if r[1]["basin"] == basin}) == 1
    pd.concat(
        [pd.read_csv(work / f"cedar/D-room-{n}/tails.csv") for n in [1, 2]]
    ).to_csv(out / "tails.csv", index=False, float_format="%.10g")
    daily = []
    for _, b, m, arm, n in jobs:
        x = pd.read_parquet(work / b / f"{m}-{arm}-{n}" / "day.parquet")
        ref = pd.read_parquet(work / b / f"{m}-{arm}-1" / "day.parquet")

        for name in [
            "precip",
            "tail",
            "source",
            "liquid",
            "swe",
            "demand",
            "uptake",
            "et",
            "lateral",
            "surface",
            "delivery",
        ]:
            delta = x[name] - ref[name]
            day = delta.abs().idxmax()
            daily.append(
                {
                    "basin": b,
                    "mode": m,
                    "arm": arm,
                    "n": n,
                    "field": name,
                    "largest_date": day.date() if delta.any() else "",
                    "daily_change": delta.loc[day],
                    "total": x[name].sum(),
                    "change": delta.sum(),
                }
            )
    pd.DataFrame(daily).to_csv(
        out / "differences.csv", index=False, float_format="%.10g"
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]), int(sys.argv[3]))
