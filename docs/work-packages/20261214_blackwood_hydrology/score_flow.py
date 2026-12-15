"""Rank full routed trials with discharge observations from the training years."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "20261214_cedar_calibration"))
from score import metrics

train = slice("1982-01-01", "1985-12-31")
test = slice("1986-01-01", "1992-09-29")
days = pd.date_range("1980-01-01", "1992-12-31", name="date")


def data(path, years):
    a = pd.read_csv(path / "routed/water_events.csv")
    dates = days[days.year < 1980 + years]
    assert len(a) == len(dates) and a.element.eq(892).all(), path
    assert np.array_equal(a.year, dates.year) and np.array_equal(a.day, dates.dayofyear)
    assert np.isfinite(a.values).all() and (a.values >= 0).all(), path
    a.index = dates
    return pd.DataFrame(
        {"q": a.volume_m3 / 86400, "sed": a.outlet_sediment_kg, "peak": a.peak_m3_s}
    )


def inputs():
    d = pd.read_csv(here / "observed.csv", index_col=0, parse_dates=[0])
    assert d.index.equals(days)
    assert d.loc["1982":"1992-09-29"].notna().all().all()
    return d


def grid(file):
    return pd.read_csv(
        here / file, sep=r"\s+", names=["name", "kcb", "snow_c", "rock", "gw", "years"]
    )


def rank(work, files):
    obs = inputs().loc[train, "q"]
    rows = []
    for f in files:
        for row in grid(f).to_dict("records"):
            q = data(work / row["name"], row["years"]).loc[train, "q"]
            rows.append({**row, "eligible": row["kcb"] >= 0.65, **metrics(q, obs)})
    table = pd.DataFrame(rows)
    table["absolute_bias"] = table.bias_pct.abs()
    return table.sort_values(
        ["eligible", "kge", "absolute_bias"], ascending=[False, False, True]
    ).drop(columns="absolute_bias")


if __name__ == "__main__":
    result = rank(Path(sys.argv[1]), sys.argv[2:])
    result.to_csv(Path(sys.argv[1]) / "training.csv", index=False, float_format="%.12g")
    print(
        result[
            ["name", "eligible", "kge", "nse", "bias_pct", "r", "sd_ratio", "q95_cms"]
        ]
        .round(4)
        .to_string(index=False)
    )
