"""Wet-day temperature comparison. Run from the Forest repository root."""

import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.interpolate import PchipInterpolator
from sun import geometry, shortwave

HUMIDITY = Path(__file__).resolve().parents[1] / "humidity"
sys.path.insert(0, str(HUMIDITY))
from evaluate import SITES, complete, estimate, inputs, probe

FEATURES = {
    "three_day": ["range_c", "previous", "next_day"],
    "daylight": ["range_c", "previous", "next_day", "season"],
    "solar": ["range_c", "previous", "next_day", "season", "radiation"],
}
METHODS = ["forest", "hermite", "midpoint", *FEATURES, "stretched", "observed"]


def airport(tmp, exe, site, offset):
    obs, _ = inputs(tmp, site)
    x, d = complete(obs, offset)
    lat = x.lat.iloc[0]
    j = d.index.day_of_year
    first = d.index.to_series().diff().ne(pd.Timedelta(days=1))
    x["forest"] = probe(exe, [np.full(len(d), lat), j, d.tmin, d.tmax, first]).ravel()
    d["midpoint"] = (d.tmax + d.tmin) / 2
    d["range_c"] = d.tmax - d.tmin
    d["previous"] = d.midpoint.shift(freq="1D") - d.midpoint
    d["next_day"] = d.midpoint.shift(freq="-1D") - d.midpoint
    d["wet_day"] = x.p01m.gt(0).groupby(x.day).any()
    length, incoming = geometry(lat, j.to_numpy())
    d["season"] = d.range_c * (length - 12)
    d["clearness"] = (
        shortwave(tmp, site, lat, x.lon.iloc[0]).reindex(d.index) / incoming
    )
    d["radiation"] = d.range_c * d.clearness
    # MetSim-style PCHIP. Fit only within consecutive runs and score interior days.
    start = 24 * np.arange(len(d))
    rise = start + 12 - length / 2
    times = np.column_stack([rise, rise + 0.67 * length])
    values = d[["tmin", "tmax"]].to_numpy()
    air = np.full((len(d), 24), np.nan)
    for idx in np.split(np.arange(len(d)), np.flatnonzero(first)[1:]):
        if len(idx) >= 3:
            interp = PchipInterpolator(
                times[idx].ravel(), values[idx].ravel(), extrapolate=False
            )
            air[idx] = interp(start[idx, None] + np.arange(1, 25))
    x["hermite"] = air.ravel()
    x["hour"] = np.tile(np.arange(24), len(d))
    return x.join(
        d[d.wet_day].dropna(subset=["previous", "next_day"]), on="day", how="inner"
    )


def fit_profiles(data, models):
    # Fit all 24 temperatures of each wet day. No hourly precipitation timing in features.
    test = data[data.day.dt.year >= 2021].copy()
    for site in data.station.unique():
        fit = data[(data.station != site) & (data.day < "2020-12-31")]
        for h, train in fit.groupby("hour"):
            mask = (test.station == site) & (test.hour == h)
            row = test.loc[mask]
            for method, features in models.items():
                coef = np.linalg.lstsq(
                    train[features], train.tmpc - train.midpoint, rcond=None
                )[0]
                estimate_c = row.midpoint + row[features].to_numpy() @ coef
                test.loc[mask, method] = estimate_c.clip(row.tmin, row.tmax)
    return test


def predictions(data):
    test = fit_profiles(data, FEATURES)
    # Sensitivity only. Force every predicted day to attain both input extrema.
    days = test.groupby(["station", "day"]).daylight
    low, high = days.transform("min"), days.transform("max")
    assert (high > low).all()
    test["stretched"] = test.tmin + test.range_c * (test.daylight - low) / (high - low)
    test["stretched"] = test.stretched.clip(test.tmin, test.tmax)
    test["observed"] = test.tmpc
    assert np.isfinite(test[METHODS]).all().all()
    return test.reset_index(drop=True)


def score(test, exe, tmp):
    # Station dates repeat. Use a row key for the shared humidity evaluator.
    pairs = test[["tmin", "tmax", "vpdmin", "vpdmax"]]
    results = []
    hourly = test[
        ["station", "valid", "day", "tmpc", "phase", "p01m", "clearness", *METHODS]
    ].copy()
    for method in METHODS:
        out = estimate(exe, test.assign(day=test.index), pairs, test[method].to_numpy())
        hourly[method + "_snow"] = out.H4_snow
        out["day"] = test.day
        out = out[out.H4.notna()]
        for site, group in [("ALL", out), *out.groupby("station")]:
            days = group.groupby(["station", "day"])
            assert days.size().eq(24).all()
            for sample, b in [
                ("wet_day", group),
                ("wet", group[group.wet]),
                ("transition", group[group.wet & group.tmpc.between(-3, 5)]),
            ]:
                err = b.air - b.tmpc
                y = b[b.wet & b.phase.notna()]
                hit = (y.H4_snow >= 0.5) == y.phase
                row = {
                    "site": site,
                    "sample": sample,
                    "method": method,
                    "n": len(b),
                    "bias_c": err.mean(),
                    "mae_c": abs(err).mean(),
                    "rmse_c": np.sqrt((err**2).mean()),
                    "dew_mae_c": abs(b.H4 - b.dwpc).mean(),
                    "outside": b.outside.sum(),
                }
                if sample == "wet_day":
                    row.update(
                        min_mae_c=abs(days.air.min() - days.tmpc.min()).mean(),
                        max_mae_c=abs(days.air.max() - days.tmpc.max()).mean(),
                        freezing_hour_bias=(
                            b.air.le(0).astype(int) - b.tmpc.le(0).astype(int)
                        ).sum()
                        / len(days),
                    )
                else:
                    row.update(
                        labels=len(y),
                        correct=hit.sum(),
                        accuracy=hit.mean(),
                        mse=((y.H4_snow - y.phase) ** 2).mean(),
                    )
                results.append(row)
    hourly.to_csv(tmp / "hourly.csv", index=False)
    pd.DataFrame(results).to_csv(
        tmp / "temperature.csv", index=False, float_format="%.8g"
    )


def main(tmp):
    tmp.mkdir(exist_ok=True, parents=True)
    for mod in ["solar", "portable", "phase"]:
        shutil.copy(Path("src/continuous") / (mod + ".rs"), tmp)
    shutil.copy(HUMIDITY / "probe.rs", tmp)
    exe = tmp / "probe"
    subprocess.run(
        ["rustc", "--edition=2024", "-O", tmp / "probe.rs", "-o", exe], check=True
    )
    data = pd.concat(
        [airport(tmp, exe, s, o) for s, o in SITES.items()], ignore_index=True
    )
    score(predictions(data), exe, tmp)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
