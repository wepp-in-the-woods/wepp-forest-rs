"""Audit the 2,335 OFE water rows and the actual passes on May 19, 2005."""

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "spring"))
from extract import DATES, WAT
from study import SITES

DATE = pd.Timestamp("2005-05-19")
IDX = DATES.get_loc(DATE)


def get(h):
    n = SITES["size"].at[h]
    f = a.control.parent.parent / f"260430/hills/{h}/output/H{h}.wat.dat"
    rows = np.loadtxt(
        f, skiprows=28 + (IDX - 1) * n, max_rows=2 * n, usecols=range(len(WAT))
    )
    q = {"F": rows}
    for k, folder in folders.items():
        path = folder / f"hills/{h}/interchange/H.wat.parquet"
        names = [c if c != "Total-Soil" else "Total-Soil Water" for c in WAT]
        names.append("InterceptionStorage")
        ds = pq.ParquetFile(path)
        data = ds.read(columns=names, use_threads=False).slice((IDX - 1) * n, 2 * n)
        q[k] = np.column_stack([data[c].to_numpy() for c in names]).astype(float)
    out = []
    for k, v in q.items():
        assert (
            np.isfinite(v).all()
            and (v[:, 2] == 2005).all()
            and (v[:n, 1] == 138).all()
            and (v[n:, 1] == 139).all()
        )
        assert (v[:, 0] == np.tile(np.arange(1, n + 1), 2)).all()
        area = v[n:, 19]
        assert (area == v[:n, 19]).all()
        earlier = v[:n]
        x = v[n:]
        lat = x[:, 12] * area / 1000
        arrivals = x[:, 11] * area / 1000
        for i in range(n):
            out.append(
                [
                    k,
                    h,
                    i + 1,
                    n,
                    area[i],
                    earlier[i, 15],
                    x[i, 15],
                    earlier[i, 20],
                    x[i, 20],
                    x[i, 4],
                    x[i, 6:9].sum(),
                    x[i, 9],
                    lat[i],
                    arrivals[i],
                    arrivals[i] - (lat[i - 1] if i else 0.0),
                    x[i, 5] * area.sum() / 1000 if i == n - 1 else 0.0,
                    earlier[i, 21] if k != "F" else None,
                ]
            )
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("control", type=Path)
    ap.add_argument("work", type=Path)
    ap.add_argument("--workers", type=int, default=6)
    a = ap.parse_args()
    folders = {"S": a.control / "full/standard", "D": a.control / "full/distributed"}
    with ProcessPoolExecutor(a.workers) as pool:
        rows = [r for block in pool.map(get, range(1, 602)) for r in block]
    df = pd.DataFrame(
        rows,
        columns=[
            "model",
            "hill",
            "ofe",
            "n",
            "area_m2",
            "opening_swe_mm",
            "closing_swe_mm",
            "opening_soil_mm",
            "closing_soil_mm",
            "liquid_mm",
            "et_mm",
            "deep_mm",
            "lateral_m3",
            "received_m3",
            "link_error_m3",
            "toe_surface_m3",
            "opening_carry_mm",
        ],
    )
    df.to_csv(a.work / "event.csv", index=False, float_format="%.12g")
    df["single"] = df.n == 1
    df["soil_gain_mm"] = df.closing_soil_mm - df.opening_soil_mm
    df["toe_m3"] = df.lateral_m3.where(df.ofe == df.n, 0)

    df["abs_link"] = df.link_error_m3.abs()
    for c in df.filter(regex="_mm$"):
        df[c.replace("_mm", "_m3")] = df.pop(c) * df.area_m2 / 1000
    print(df.groupby(["model", "single"]).sum().T.round(3).to_string())
    print(
        df.loc[
            df.groupby("model").abs_link.idxmax(),
            ["model", "hill", "ofe", "link_error_m3"],
        ]
    )
    v = df[df.ofe == df.n].pivot(index="hill", columns="model", values="lateral_m3")
    print(v.assign(gap=v.F - v.S).sort_values("gap").iloc[[0, 1, -1, -2, -3, -4, -5]])
