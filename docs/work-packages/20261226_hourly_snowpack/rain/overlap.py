"""Reconcile the daily estimate against hourly snow states and published WAT rows."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

DAYS = pd.date_range("1995-01-01", "2003-09-29")
START = (DAYS[0] - pd.Timestamp("1980-01-01")).days
YEAR = np.flatnonzero(DAYS.day_of_year == 1)
COLUMNS = [
    "opening_m",
    "snow_m",
    "rain_m",
    "contact",
    "same_day_pack",
    "remains",
    "ge1",
    "ge10",
    "ge50",
    "ge100",
    "gross_melt_m",
    "freeze_m",
    "wind_rain",
    "dew_rain",
    "unmixed",
    "closing_m",
]


def table(path, cols):
    t = pq.ParquetFile(path).read(columns=cols, use_threads=False)
    return {k: c.to_numpy() for k, c in zip(cols, t.columns, strict=True)}


def extract(job):
    folder, trace, i = job
    path = folder / f"hills/{i}/interchange/H.wat.parquet"
    t = table(path, ["year", "julian", "Area", "OFE", "Snow-Water", "P"])
    n = int(t["OFE"].max())
    t = {k: x.reshape(-1, n)[START - 1 : START + len(DAYS)] for k, x in t.items()}
    area = t["Area"][0]
    assert (t["Area"] == area).all() and (t["OFE"] == np.arange(1, n + 1)).all()
    assert (t["year"][1:] == DAYS.year.to_numpy()[:, None]).all()
    assert (t["julian"][1:] == DAYS.day_of_year.to_numpy()[:, None]).all()
    prior = t["Snow-Water"][:-1]
    today = t["Snow-Water"][1:]
    precip = t["P"][1:]
    log = np.loadtxt(trace / f"{i}.csv", delimiter=",", ndmin=2)
    y, j, o = log[:, :3].astype(int).T
    d = YEAR[y - 1995] + j - 1
    c = o - 1
    assert (np.diff(d * n + c) > 0).all() and (DAYS.day_of_year[d] == j).all()
    x = {k: v for k, v in zip(COLUMNS, log[:, 3:].T, strict=True)}
    snow = np.zeros_like(precip)
    snow[d, c] = x["snow_m"] * 1000
    rain = precip - snow
    day = np.maximum(rain, 0) * (prior > 0)
    actual = x["rain_m"] * 1000
    assert (x["contact"] >= 0).all() and (x["contact"] <= actual + 1e-8).all()
    assert (x["same_day_pack"] <= x["contact"]).all()
    err = np.array(
        [
            abs(prior[d, c] - x["opening_m"] * 1000).max(),
            abs(today[d, c] - x["closing_m"] * 1000).max(),
            abs(rain[d, c] - actual).max(),
        ]
    )
    assert np.array_equal(prior[d, c] > 0, x["opening_m"] > 0)
    logged = np.zeros_like(precip)
    logged[d, c] = actual
    err = np.r_[err, abs((logged - rain) * (prior > 0)).max()]
    # Area-weight before summing OFEs into hills or aggregating across dates.
    totals = {
        name: (a * area).sum(axis=1)
        for name, a in [
            ("precip", precip),
            ("snow", snow),
            ("rain", rain),
            ("daily", day),
        ]
    }
    x["on_open_day"] = actual * (x["opening_m"] > 0)
    for name, val in x.items():
        if name in ("opening_m", "closing_m", "snow_m", "rain_m"):
            continue
        totals[name] = np.bincount(d, weights=val * area[c], minlength=len(DAYS)) * (
            1000 if name.endswith("_m") else 1
        )
    return area.sum(), np.column_stack(list(totals.values())), list(totals), err


def compute(folder, trace, workers):
    audit = pd.read_csv(folder / "audit.csv")
    area = total = 0.0
    errors = np.zeros(4)
    with ProcessPoolExecutor(workers) as pool:
        for weight, values, names, err in pool.map(
            extract, [(folder, trace, i) for i in audit.hill], chunksize=4
        ):
            area += weight
            total += values
            errors = np.maximum(errors, err)
    df = pd.DataFrame(total / area, index=DAYS, columns=names)
    base = pd.read_parquet(folder / "all.parquet").loc[DAYS]
    for col in ["snow", "precip"]:
        np.testing.assert_allclose(df[col], base[col], atol=1e-8, rtol=0)
    df["after_loss"] = df.on_open_day - df.same_day_pack
    df["new_today"] = df.contact - df.same_day_pack
    np.testing.assert_allclose(
        df.contact, df.on_open_day - df.after_loss + df.new_today, atol=1e-10
    )
    print(folder, errors, abs(df.on_open_day - df.daily).max(), flush=True)
    return df.rename(columns={"gross_melt_m": "gross_melt", "freeze_m": "freeze"})


if __name__ == "__main__":
    archive, work = map(Path, sys.argv[1:3])
    for basin in ["cedar", "blackwood"]:
        for mode in sys.argv[4:]:
            df = compute(archive / basin / mode, work / basin / mode, int(sys.argv[3]))
            print(df.sum().round(4).to_dict(), flush=True)
            df.to_parquet(work / f"{basin}-{mode}.parquet")
