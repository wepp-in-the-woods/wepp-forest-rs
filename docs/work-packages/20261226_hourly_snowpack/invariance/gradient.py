"""Compare the same 20 m strips across grids, independent of cell count."""

import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from check import BASINS, read


def strips(task):
    root, b, m, n = task
    home = root / b / f"{m}-room-{n}"
    last = 2002 if b == "cedar" else 2025
    dates = pd.date_range("1980-01-01", "2003-12-31" if b == "cedar" else "2025-12-31")
    w = read(
        home / "hills/1/interchange/H.wat.parquet",
        [
            "OFE",
            "Area",
            "SoilWaterTotal",
            "ProfilePorosityCap",
            "frozwt",
            "Ep",
            "Es",
            "Er",
        ],
        dates,
    )
    assert (w["OFE"] == np.arange(1, n + 1)).all() and (w["Area"] == 12800 / n).all()
    with (home / "1.err").open("rb") as log:
        a = np.loadtxt(
            (line[5:] for line in log if line.startswith(b"ROOT,")),
            delimiter=",",
            usecols=[0, 1, 2, 7, 8, 9, 10],
        ).reshape(len(dates), n, 7)
    assert (a[:, :, 0] == dates.year.to_numpy()[:, None]).all()
    assert (a[:, :, 1] == dates.day_of_year.to_numpy()[:, None]).all()
    assert (a[:, :, 2] == w["OFE"]).all()
    jas = (dates.year >= 1982) & (dates.year <= last) & dates.month.isin([7, 8, 9])
    et = (w["Ep"] + w["Es"] + w["Er"])[jas]
    capacity = w["ProfilePorosityCap"][jas]
    assert (capacity > 0).all()
    wetness = 100 * w["SoilWaterTotal"][jas] / capacity
    ice = w["frozwt"][jas]
    demand = np.maximum(0, a[:, :, 3] - a[:, :, 4])[jas] * 1000
    uptake = (a[:, :, 5] - a[:, :, 4] + a[:, :, 6])[jas] * 1000
    ny = last - 1981
    reference = pd.read_parquet(home / "day.parquet")
    assert reference.index.equals(dates)
    np.testing.assert_allclose(
        uptake.mean(axis=1), reference.uptake.to_numpy()[jas], atol=0.001, rtol=0
    )
    bands = [("plane", slice(None))]
    if n > 1:
        bands.extend(
            (f"{20 * j}-{20 * (j + 1)}", slice(j * n // 4, (j + 1) * n // 4))
            for j in range(4)
        )
    rows = []
    for band, col in bands:

        def seasonal(x, col=col):
            return x[:, col].sum(axis=0).mean() / ny

        rows.append(
            {
                "basin": b,
                "mode": m,
                "n": n,
                "length_m": 80 / n,
                "band_m": band,
                "pore_filled_pct": wetness[:, col].mean(),
                "ice_mm": ice[:, col].mean(),
                "demand_mm": seasonal(demand),
                "uptake_mm": seasonal(uptake),
                "unmet_mm": seasonal(demand - uptake),
                "et_mm": seasonal(et),
            }
        )
    return rows


def main(archive, work):
    jobs = [
        (work if n == 80 else archive, b, m, n)
        for b, m, n in product(BASINS, "DS", [1, 4, 20, 40, 80])
    ]
    with ProcessPoolExecutor(6) as pool:
        frames = list(pool.map(strips, jobs))
    pd.DataFrame(row for block in frames for row in block).to_csv(
        work / "gradient.csv", index=False, float_format="%.10g"
    )


if __name__ == "__main__":
    main(*(Path(s).resolve() for s in sys.argv[1:]))
