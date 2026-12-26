"""Temporal and geographic tests of storm predictors, independent of model runs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sun import fetch, geometry, shortwave
from temperature import FEATURES, fit_profiles

SITES = [
    "CA_Yosemite_Village_12_W",
    "OR_Corvallis_10_SSW",
    "CO_Boulder_14_W",
    "KS_Manhattan_6_SSW",
    "FL_Sebring_23_SSE",
    "NY_Ithaca_13_E",
]
BASE = "https://www.ncei.noaa.gov/pub/data/uscrn/products/subhourly01"
TARGETS = ["wet_hours", "fraction30", "equivalent_hours"]
BOUNDS = [24, 1, 24]


def station(tmp, site):
    parts = []
    for year in range(2017, 2026):
        name = f"CRNS0101-05-{year}-{site}.txt"
        path = tmp / name
        print(name, fetch(path, f"{BASE}/{year}/{name}"))
        parts.append(
            pd.read_csv(
                path, sep=r"\s+", header=None, usecols=[3, 4, 6, 7, 8, 9, 10, 11]
            )
        )
    x = pd.concat(parts, ignore_index=True)
    x.columns = ["date", "end", "lon", "lat", "temp", "p", "sw", "flag"]
    # Local-standard end labels. Shift 00:00 back into the day just completed.
    stamp = pd.to_datetime(x.date.astype(str), format="%Y%m%d") + pd.to_timedelta(
        60 * (x.end // 100) + x.end % 100 - 5, unit="min"
    )
    assert (
        stamp.is_monotonic_increasing
        and stamp.is_unique
        and (stamp.dt.minute % 5 == 0).all()
    )
    x.index = stamp.dt.normalize()
    x = x.loc[(x.index.year >= 2017) & (x.index.year <= 2025)]
    lat, lon = x.lat.iloc[0], x.lon.iloc[0]
    assert (x.lat - lat).abs().max() < 0.05 and (x.lon - lon).abs().max() < 0.05
    # One missing or flagged sample removes the whole day from all comparisons.
    x = x[(x.p >= 0) & (x.temp != -9999) & (x.sw != -99999) & (x.flag == 0)]
    x = x[x.groupby(level=0).p.transform("size") == 288]
    day = x.groupby(level=0).agg(
        tmin=("temp", "min"), tmax=("temp", "max"), sw=("sw", "mean")
    )
    p = x.p.to_numpy().reshape(-1, 288)
    amount = p.sum(axis=1)
    # Use integer tenths of a millimetre so single-burst days have exactly unit ratio.
    units = np.rint(p * 10).astype(int)
    np.testing.assert_allclose(units.sum(axis=1) / 10, amount)
    rolling = np.lib.stride_tricks.sliding_window_view(units, 6, axis=1).sum(axis=2)
    wet = amount > 0
    print(site, "complete", len(day), "wet", wet.sum())
    # Repeat the airport temperature test using colocated radiometers and hourly means.
    t = x.temp.to_numpy().reshape(-1, 24, 12).mean(axis=2)
    midpoint = pd.Series((t.min(axis=1) + t.max(axis=1)) / 2, index=day.index)
    day["previous"] = midpoint.shift(freq="1D") - midpoint
    day["next_day"] = midpoint.shift(freq="-1D") - midpoint
    day = day.loc[wet].copy()
    day["site"] = site
    day["lat"] = lat
    day["mm"] = units[wet].sum(axis=1) / 10
    day["wet_hours"] = (p[wet] > 0).sum(axis=1) / 12
    ratio = rolling[wet].max(axis=1) / units[wet].sum(axis=1)
    day["fraction30"] = ratio
    assert ((ratio > 0) & (ratio <= 1)).all()
    # Continuous limit at ratio=1. Duration here is a proxy, not a generated storm.
    span = np.zeros_like(ratio)
    span[ratio < 1] = -3.99 / (2 * np.log1p(-ratio[ratio < 1]))
    day["equivalent_hours"] = np.minimum(24, span)
    length, energy = geometry(lat, day.index.day_of_year.to_numpy())
    day["length"] = length
    day["solar"] = day.sw * 0.0864 / energy
    day["grid"] = shortwave(tmp, site, lat, lon).reindex(day.index) / energy
    assert np.isfinite(day[["grid", "solar"]]).all().all()
    h = pd.DataFrame(
        {
            "station": site,
            "day": day.index.repeat(24),
            "hour": np.tile(np.arange(24), len(day)),
            "tmpc": t[wet].ravel(),
            "amount": p[wet].reshape(-1, 12).sum(axis=1),
        }
    )
    h["tmin"] = h.groupby("day").tmpc.transform("min")
    h["tmax"] = h.groupby("day").tmpc.transform("max")
    h["midpoint"] = (h.tmin + h.tmax) / 2
    h["range_c"] = h.tmax - h.tmin
    h = h.join(day[["previous", "next_day", "length", "grid", "solar"]], on="day")
    h["season"] = h.range_c * (h.length - 12)
    h["radiation"] = h.range_c * h.solar
    h["grid_k"] = h.range_c * h.grid
    return day.reset_index(names="day"), h.drop(columns=["solar", "grid"]).dropna()


def radiometers(places, tmp):
    methods = {**FEATURES, "grid": [*FEATURES["daylight"], "grid_k"]}
    test = fit_profiles(pd.concat(places, ignore_index=True), methods)
    assert test[list(methods)].notna().all().all()
    test.to_csv(tmp / "radiometers.csv", index=False)
    rows = []
    for site, y in [("ALL", test), *test.groupby("station")]:
        wet = y[y.amount > 0]
        for sample, b in [("wet", wet), ("transition", wet[wet.tmpc.between(-3, 5)])]:
            if b.empty:
                continue
            for key in methods:
                err = b[key] - b.tmpc
                rows.append(
                    {
                        "site": site,
                        "sample": sample,
                        "method": key,
                        "n": len(b),
                        "bias_c": err.mean(),
                        "mae_c": abs(err).mean(),
                        "rmse_c": np.sqrt((err**2).mean()),
                    }
                )
    pd.DataFrame(rows).to_csv(tmp / "sensor.csv", index=False, float_format="%.8g")


def forecast(x, transfer):
    # Estimate the conditional mean, with the same paired days for every model.
    test = x.day.dt.year >= 2021
    month = x.day.dt.month.astype(str)
    log = np.log(x.mm)
    inputs = pd.DataFrame(
        {
            "constant": 1,
            "log": log,
            "square": log**2,
            "lat": x.lat,
            "daylight": x.length,
            "mid": (x.tmin + x.tmax) / 2,
            "range": x.tmax - x.tmin,
            "solar": x.solar,
            "grid": x.grid,
        }
    )
    features = ["constant", "log", "square"]
    models = {"amount": features}
    # Same-site control has separate monthly intercepts per station.
    category = month if transfer else x.site + "-" + month
    # Only evaluate intercepts represented during training.
    test_rows = test & category.isin(category[~test])
    dummy = pd.get_dummies(category, drop_first=True, dtype=float)
    inputs = inputs.join(dummy)
    season = features + list(dummy)
    models["month"] = season
    if transfer:
        season = season + ["lat"]
        models["latitude"] = season
    models["daylight"] = season + ["daylight"]
    models["no_geometry"] = features + list(dummy) + ["mid", "range"]
    models["temperature"] = models["daylight"] + ["mid", "range"]
    for key in ["solar", "grid"]:
        models[key] = models["temperature"] + [key]
        models[key + "_only"] = models["month"] + [key]
    rows = []
    for method, cols in models.items():
        pred = np.full((len(x), 3), np.nan)
        for site in SITES if transfer else [None]:
            train = ~test if site is None else ~test & x.site.ne(site)
            score = test_rows if site is None else test_rows & x.site.eq(site)
            fit = np.linalg.lstsq(
                inputs.loc[train, cols], x.loc[train, TARGETS], rcond=None
            )[0]
            pred[score] = np.clip(inputs.loc[score, cols].to_numpy() @ fit, 0, BOUNDS)
        assert np.isfinite(pred[test_rows]).all()
        y = x.loc[test_rows].copy()
        for j, key in enumerate(TARGETS):
            y[key + "_hat"] = pred[test_rows, j]
        y["method"] = method
        y["split"] = "transfer" if transfer else "future"
        rows.append(y)
    return pd.concat(rows, ignore_index=True)


def summarize(out):
    scores = []
    for (split, method), y in out.groupby(["split", "method"]):
        for site, b in [("ALL", y), *y.groupby("site")]:
            samples = {
                "wet": b,
                "warm": b[b.tmin > 0],
                "one_mm": b[b.mm >= 1],
                "interior": b[(b.fraction30 < 1) & (b.equivalent_hours < 24)],
            }
            for sample, s in samples.items():
                row = {
                    "split": split,
                    "site": site,
                    "sample": sample,
                    "method": method,
                    "n": len(s),
                }
                for target in TARGETS:
                    diff = s[target + "_hat"] - s[target]
                    row[target + "_mae"] = abs(diff).mean()
                    row[target + "_rmse"] = np.sqrt((diff**2).mean())
                    row[target + "_bias"] = diff.mean()
                scores.append(row)
    return pd.DataFrame(scores)


def main(tmp):
    tmp.mkdir(parents=True, exist_ok=True)
    daily, hourly = zip(*(station(tmp, s) for s in SITES))
    radiometers(hourly, tmp)
    data = pd.concat(daily, ignore_index=True)
    data.to_csv(tmp / "storms.csv", index=False)
    result = pd.concat([forecast(data, False), forecast(data, True)], ignore_index=True)
    result.to_csv(tmp / "forecasts.csv", index=False)
    summarize(result).to_csv(tmp / "duration.csv", index=False, float_format="%.8g")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
