"""Score daily mean outlet discharge in m³/s. Select using training dates only."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

DAYS = pd.date_range("1980-01-01", "2003-12-31", name="date")
TRAIN = slice("1982-01-01", "1994-12-31")
TEST = slice("1995-01-01", "2003-09-29")
DAY_SECONDS = 86400
CFS_TO_CMS = 0.3048**3


def gauge(work):
    df = pd.read_csv(work / "gauge.csv", index_col="date", parse_dates=["date"])
    assert df.index.equals(DAYS[:8673])
    return df.mean_cfs * CFS_TO_CMS, df.estimated.astype(bool)


def checked(year, day, elements, values):
    assert np.array_equal(year, DAYS.year)
    assert np.array_equal(day, DAYS.dayofyear)
    assert np.all(elements == 1235)
    assert np.isfinite(values).all() and (values >= 0).all()
    return pd.Series(values / DAY_SECONDS, index=DAYS)


def rust(root):
    raw = pd.read_csv(root / "routed/water_events.csv")
    return checked(raw.year, raw.day, raw.element, raw.volume_m3.to_numpy())


def forest(root):
    # WSHCHR format 106 prints the outflow in the sixth column, in m³.
    rows = np.array(
        [
            line.split()
            for line in (root / "runs/chanwb.out").read_text().splitlines()
            if line.split() and line.split()[0].isdigit()
        ],
        dtype=float,
    )
    assert rows.shape == (len(DAYS), 10) and np.all(rows[:, 3] == 371)
    return checked(rows[:, 0], rows[:, 1], rows[:, 2], rows[:, 5])


def forest_events(root):
    # EBE years are one-based simulation years. All Cedar outlet days
    # are above the 0.005 m³ printing threshold.
    data = np.loadtxt(
        root / "output/ebe_pw0.txt", skiprows=9, usecols=(0, 1, 2, 5, 6, 10)
    )
    assert data.shape == (len(DAYS), 6)
    assert np.array_equal(data[:, 0], DAYS.day)
    assert np.array_equal(data[:, 1], DAYS.month)
    assert np.array_equal(data[:, 2], DAYS.year - DAYS.year[0] + 1)
    assert np.all(data[:, 5] == 1235)
    return pd.DataFrame(
        data[:, 3:5], index=DAYS, columns=["peak_m3_s", "outlet_sediment_kg"]
    )


def metrics(sim, obs):
    assert sim.index.equals(obs.index)
    x, y = sim.to_numpy(), obs.to_numpy()
    r = np.corrcoef(x, y)[0, 1]
    alpha = x.std() / y.std()
    beta = x.mean() / y.mean()
    err = x - y
    return {
        "days": len(x),
        "kge": 1 - np.linalg.norm([r - 1, alpha - 1, beta - 1]),
        "nse": 1 - np.sum(err**2) / np.sum((y - y.mean()) ** 2),
        "r": r,
        "sd_ratio": alpha,
        "bias_pct": 100 * (beta - 1),
        "mae_cms": np.abs(err).mean(),
        "rmse_cms": np.sqrt(np.mean(err**2)),
        "mean_cms": x.mean(),
        "observed_mean_cms": y.mean(),
        "volume_m3": x.sum() * DAY_SECONDS,
        "observed_m3": y.sum() * DAY_SECONDS,
        "q05_cms": np.quantile(x, 0.05),
        "q95_cms": np.quantile(x, 0.95),
        "max_cms": x.max(),
        "max_date": sim.idxmax().date()
        if isinstance(sim.index, pd.DatetimeIndex)
        else None,
    }


def compare(left, right):
    assert left.index.equals(right.index)
    diff = right - left
    date = diff.abs().idxmax()
    return {
        "days": len(left),
        "volume_a_m3": left.sum() * DAY_SECONDS,
        "volume_b_m3": right.sum() * DAY_SECONDS,
        "net_m3": diff.sum() * DAY_SECONDS,
        "bias_pct": 100 * diff.sum() / left.sum(),
        "abs_daily_volume_pct": 100 * diff.abs().sum() / left.sum(),
        "mae_cms": diff.abs().mean(),
        "rmse_cms": np.sqrt((diff**2).mean()),
        "r": left.corr(right),
        "worst_date": date.date(),
        "a_cms": left.loc[date],
        "b_cms": right.loc[date],
        "worst_change_cms": diff.loc[date],
    }


def select(work, names):
    obs, _ = gauge(work)
    rows = []
    for name in names:
        sim = rust(work / name)
        rows.append(dict(case=name, **metrics(sim.loc[TRAIN], obs.loc[TRAIN])))
    result = pd.DataFrame(rows).sort_values("kge", ascending=False)
    result.to_csv(work / "training.csv", index=False, float_format="%.12g")
    print(result.iloc[:, :12].to_string(index=False))
    (work / "selection.txt").write_text(result.iloc[0]["case"] + "\n")


if __name__ == "__main__":
    select(Path(sys.argv[1]), sys.argv[2:])
