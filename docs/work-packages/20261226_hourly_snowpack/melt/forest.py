"""Read only the frozen N5 distributed histories. One row per hillslope OFE."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq


def read(f, cols):
    t = pq.ParquetFile(f).read(columns=cols, use_threads=False)
    return {name: c.to_numpy() for name, c in zip(cols, t.columns)}


def extract(job):
    folder, i = job
    src = folder / f"hills/{i}/interchange"
    e = read(src / "H.element.parquet", ["OFE", "Cancov"])
    a = read(
        src / "H.wat.parquet",
        ["year", "julian", "OFE", "Area", "Snow-Water", "P", "RM"],
    )
    n = int(max(a["OFE"]))
    a = {k: v.reshape(-1, n) for k, v in a.items()}
    assert (a["OFE"] == np.arange(1, n + 1)).all()
    t = np.loadtxt(
        folder / f"runs/p{i}.cli",
        skiprows=15,
        max_rows=len(a["year"]),
        usecols=[2, 3, 7, 8, 9, 10, 12, 0, 1],
    )
    assert np.array_equal(a["year"][:, 0], t[:, 0])
    dates = pd.date_range("1980-01-01", periods=len(t))
    assert np.array_equal(dates.day_of_year, a["julian"][:, 0])
    assert np.array_equal(dates.day, t[:, 7]) and np.array_equal(dates.month, t[:, 8])
    period = (t[:, 0] >= 1995) & (
        (t[:, 0] < 2003) | ((t[:, 0] == 2003) & (a["julian"][:, 0] <= 272))
    )
    start = np.flatnonzero(a["julian"][:, 0] == 1)
    snow = np.zeros_like(a["P"], dtype=float)
    if (folder / f"{i}.log").stat().st_size:
        year, day, ofe, s, omitted = np.loadtxt(
            folder / f"{i}.log", delimiter=",", usecols=(1, 2, 3, 4, 7), ndmin=2
        ).T
        assert not omitted.any()
        snow[
            start[year.astype(int) - 1980] + day.astype(int) - 1, ofe.astype(int) - 1
        ] = 1000 * s
    out = []
    for j in range(n):
        cover = e["Cancov"][e["OFE"] == j + 1]
        swe = a["Snow-Water"][:, j]
        old = np.r_[0, swe[:-1]]
        rain = a["P"][:, j] - snow[:, j]
        ros = period & (old > 0) & (rain > 0)
        weights = np.where(ros, rain, 0.0)
        totals = {
            "hill": i,
            "ofe": j + 1,
            "area": a["Area"][0, j],
            "cover": np.mean(cover),
            "cmin": np.min(cover),
            "cmax": np.max(cover),
            "snowdays": ((old > 0) & period).sum(),
            "ros": ros.sum(),
            "rain": weights.sum(),
            "wind": (weights * t[:, 5]).sum(),
            "dew": (weights * t[:, 6]).sum(),
            "solar": (weights * t[:, 4] * 0.04184).sum(),
            "temp": (weights * (t[:, 2] + t[:, 3]) / 2).sum(),
            "swe_0413": old[dates.get_loc("2002-04-13")],
            "precip": a["P"][:, j][period].sum(),
            "snow": snow[:, j][period].sum(),
            "balance": abs((a["P"][:, j] - a["RM"][:, j]) - (swe - old)).max(),
        }
        for y in range(1995, 2004):
            totals[f"pack{y}"] = ((old > 0) & period & (t[:, 0] == y)).sum()
        out.append(totals)
    return out


if __name__ == "__main__":
    root, out = map(Path, sys.argv[1:])
    for basin in ["cedar", "blackwood"]:
        folder = root / basin / "D-both"
        hills = pd.read_csv(folder / "audit.csv").hill
        with ProcessPoolExecutor(14) as workers:
            d = pd.DataFrame(
                [
                    x
                    for rows in workers.map(
                        extract, [(folder, i) for i in hills], chunksize=3
                    )
                    for x in rows
                ]
            )
        print(basin, len(d), d.area.sum(), flush=True)
        d.to_csv(out / f"{basin}-ofe.csv", index=False)
