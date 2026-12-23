"""Reproduce the S13 opening contrasts from archived data without running WEPP."""

import gzip
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
S12 = HERE.parent / "20261223_blackwood_diagnosis"
DATA = HERE.parents[2] / "tests/fixtures/blackwood_snow"
HILL_AREA_M2 = 26_579_114.31  # S12 drainage/methods.md
WINDOWS = [
    ("2002-11-06", "2002-11-12"),
    ("2014-11-29", "2014-12-01"),
    ("1996-12-29", "1997-01-04"),
    ("2017-01-08", "2017-01-08"),
]


def outlet():
    daily = pd.read_csv(S12 / "calibrated/daily.csv", index_col="date", parse_dates=True)
    assert daily.index.equals(pd.date_range("1982-01-01", "2025-12-31"))
    error = daily[["F", "S", "D"]].sub(daily.obs, axis=0) * 86400 * 1000 / HILL_AREA_M2
    month = error.index.month
    print("Mean outlet errors over 44 seasons (mm)")
    for label, months in [("Nov-Dec", [11, 12]), ("Jan-Mar", [1, 2, 3]),
                          ("Apr-Jul", [4, 5, 6, 7])]:
        print(label, (error[month.isin(months)].sum() / 44).round(2).to_dict())

    # Pair November of one year with the following spring. Exclude partial pairs.
    spring = error[month.isin([4, 5, 6, 7])]
    deficit = -spring.groupby(spring.index.year).sum().loc[1983:2025]
    for label, mask in [("Nov-Dec", month >= 11), ("Nov-Mar", (month >= 11) | (month <= 3))]:
        winter = error[mask]
        year = winter.index.year + (winter.index.month >= 11)
        excess = winter.groupby(year).sum().loc[1983:2025]
        shift = np.minimum(excess, deficit).clip(lower=0)
        print(label, "mean lossless shift, 43 pairs (mm)", shift.mean().round(2).to_dict())


def ward():
    with gzip.open(DATA / "observations/848.json.gz") as raw:
        station, = json.load(raw)
    series = {}
    for record in station["data"]:
        key = record["stationElement"]["elementCode"]
        series[key] = pd.DataFrame(record["values"]).set_index("date")
    # Daily AWDB stock for date d matches the next midnight in S8's hourly archive.
    obs = pd.concat({k: series[k] for k in ("PREC", "WTEQ")}, axis=1)
    obs.index = pd.to_datetime(obs.index)
    obs = obs.reindex(pd.date_range("1982-01-01", "2025-12-31"))
    p = obs["PREC"].value.diff() * 25.4
    p.loc[(p.index.month == 10) & (p.index.day == 1)] = np.nan
    swe = obs["WTEQ"].value * 25.4
    valid = obs["PREC"].qcFlag.eq("V") & obs["WTEQ"].qcFlag.eq("V")
    return p, swe, valid & valid.shift(1, fill_value=False)


def opening():
    hill = pd.read_csv(DATA / "reference/H195.csv.gz")
    hill.index = pd.to_datetime((hill.year * 1000 + hill.julian).astype(str), format="%Y%j")
    assert hill.index.equals(pd.date_range("1980-01-01", "2025-12-31"))
    p, swe, strict = ward()
    water = pd.DataFrame({"Ward P": p, "H195 P": hill.P, "Ward dSWE": swe.diff(),
                          "H195 dSWE": hill["Snow-Water"].diff(), "H195 RM": hill.RM})
    print("Window totals (mm)")
    for start, end in WINDOWS:
        print(start, end, water.loc[start:end].sum(skipna=False).round(2).to_dict())

    days = pd.read_csv(S12 / "drainage/flows.csv", index_col="date", parse_dates=True)
    outside = days.index[~days.obs20]
    wet = (p > 0) & (hill.P > 0) & (swe.shift() == 0) & (hill["Snow-Water"].shift() == 0)
    dry = (p == 0) & (hill.P == 0) & (swe.shift() > 0) & (hill["Snow-Water"].shift() > 0)
    print("Nov-Dec outside observed top 20 weeks, summed over all selected dates (mm)")
    for label, mask in [("Wet, bare", wet), ("Dry, packed", dry)]:
        for quality, dates in [("reported", mask), ("V endpoints", mask & strict)]:
            sample = water.loc[outside[dates.loc[outside]]]
            print(label, quality, len(sample), sample.sum(skipna=False).round(2).to_dict())


if __name__ == "__main__":
    outlet()
    opening()
