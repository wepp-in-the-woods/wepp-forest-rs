"""Compare wet-day timing candidates. All fits exclude the airport being scored."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.spatial.distance import cdist
from reanalysis import hourly

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / x) for x in ("localized", "solar")]
import render
from evaluate import SITES, complete, inputs, sat
from paired import compare
from sun import geometry, shortwave

HOURS = np.arange(24)


def features(tmp, site, offset):
    x, d = complete(inputs(tmp, site)[0], offset)
    lat, lon = x.lat.iat[0], x.lon.iat[0]
    length, solar = geometry(lat, d.index.day_of_year.to_numpy())
    m = (d.tmin + d.tmax) / 2
    daily = pd.DataFrame(
        dict(
            midpoint=m,
            span=d.tmax - d.tmin,
            hours=length,
            clear=shortwave(tmp, site, lat, lon).reindex(d.index) / solar,
            rhmin=1 - d.vpdmax / sat(d.tmax),
            rhmax=1 - d.vpdmin / sat(d.tmin),
            rain=np.log1p(x.p01m.clip(lower=0).groupby(x.day).sum()),
        )
    )
    for shift in (-1, 1):
        for var in ("tmin", "tmax"):
            daily[f"{var}_{shift}"] = d[var].shift(freq=f"{shift}D") - m
    y = x.tmpc.to_numpy().reshape(-1, 24)
    usable = daily.notna().all(axis=1) & (daily.rain > 0) & (daily.span > 0)
    daily = daily[usable]
    daily.index = pd.MultiIndex.from_product(
        [[site], daily.index], names=["site", "date"]
    )
    return daily, y[usable]


def distances(mask):
    """Absolute hours to the nearest same-day occurrence, including tied reports."""
    return np.where(mask[:, None, :], abs(HOURS[:, None] - HOURS), 24).min(2)


def donors(tmp, site, day):
    features_by_site = [features(tmp, s, o) for s, o in SITES.items()]
    daily = pd.concat([f for f, _ in features_by_site])
    temp = np.concatenate([y for _, y in features_by_site])
    station, date = daily.index.get_level_values(0), daily.index.get_level_values(1)
    query = daily.loc[pd.MultiIndex.from_arrays([site, day])]
    analog = np.empty((len(day), 24))
    pair = np.empty((len(day), 2), dtype=int)
    era = np.empty_like(analog)
    for s, offset in SITES.items():
        test = site == s
        train = (station != s) & (date < "2020-12-31")
        z = daily[train]
        sd = z.std()
        dist = cdist(query[test] / sd, z / sd)
        assert np.isfinite(dist).all()
        # One closest donor for the whole shape. Use sqrt(n) local days for timing.
        k = round(np.sqrt(len(z)))
        nearest = np.argsort(dist, axis=1, kind="stable")[:, :k]
        profiles = temp[train]
        analog[test] = profiles[nearest[:, 0]]
        cold = profiles == profiles.min(1, keepdims=True)
        warm = profiles == profiles.max(1, keepdims=True)
        # Restrict solutions to pairs realized together on a donor day.
        # Ties in total loss go to the closest donor, then the earlier hours.
        loss_lo = distances(cold)[nearest].sum(1)
        loss_hi = distances(warm)[nearest].sum(1)
        hours = []
        costs = []
        for loss, mask in ((loss_lo, cold), (loss_hi, warm)):
            err = np.where(mask[nearest], loss[:, None, :], 24 * k)
            hours.append(err.argmin(2))
            costs.append(err.min(2))
        pick = (np.arange(test.sum()), np.add(*costs).argmin(1))
        pair[test] = np.column_stack([h[pick] for h in hours])
        # Routine reports near the end of each local standard hour.
        stamp = day[test, None] + (HOURS + 1 - offset) * np.timedelta64(1, "h")
        era[test] = hourly(tmp, s).loc[stamp.ravel()].to_numpy().reshape(-1, 24)
    return analog, pair, era


def constrained(base, lo, hi, anchors, adjacent):
    """Project onto the bounds and anchors while penalizing hourly jumps."""
    lower, upper = [np.broadcast_to(x, base.shape).copy() for x in (lo, hi)]
    upper[np.arange(len(base)), anchors[0].ravel()] = lo.ravel()
    lower[np.arange(len(base)), anchors[1].ravel()] = hi.ravel()
    assert (lower <= upper).all()
    linked = np.ones(base.size - 1, dtype=bool)
    linked[23::24] = adjacent
    # Hessian I + D'D has eigenvalues in [1,5]. Step 1/5 contracts by <= 0.8.
    x = base.clip(lower, upper)
    for _ in range(200):
        gradient = (x - base).ravel()
        diff = np.diff(x.ravel()) * linked
        gradient[:-1] -= diff
        gradient[1:] += diff
        update = (x - gradient.reshape(x.shape) / 5).clip(lower, upper)
        if np.max(abs(update - x)) < 1e-12:
            return update
        x = update
    raise ArithmeticError("constrained profile did not converge")


def profiles(tmp, a):
    y, base, forest = [
        a[m].to_numpy().reshape(-1, 24) for m in ("tmpc", "daylight", "forest")
    ]
    site, day = a.station.to_numpy()[::24], a.day.to_numpy()[::24]
    lo, hi = y.min(1, keepdims=True), y.max(1, keepdims=True)
    analog, pair, era = donors(tmp, site, day)

    def stretch(x):
        assert np.all(np.ptp(x, axis=1) > 0)
        return lo + (hi - lo) * (x - x.min(1, keepdims=True)) / np.ptp(
            x, axis=1, keepdims=True
        )

    def times(x):
        return x.argmin(1, keepdims=True), x.argmax(1, keepdims=True)

    learned = (pair[:, 0:1], pair[:, 1:2])
    interior = tuple(h + 1 for h in times(base[:, 1:-1]))
    adjacent = (site[1:] == site[:-1]) & (np.diff(day) == np.timedelta64(1, "D"))
    assert adjacent.sum() == 1210
    # Hindsight diagnostic. Choose the closest tied occurrence to the original anchor.
    known = tuple(
        np.where(y == target, abs(HOURS - h), 24).argmin(1, keepdims=True)
        for target, h in zip((lo, hi), interior)
    )
    models = dict(
        observed=y,
        forest=forest,
        daylight=base,
        local3=render.localized(base, lo, hi, 3),
        edges=render.localized(base, lo, hi, 3, times(base)),
        weather=render.localized(base, lo, hi, 3, learned),
        smooth=constrained(base, lo, hi, interior, adjacent),
        joint=constrained(base, lo, hi, learned, adjacent),
        analog=stretch(analog),
        era_time=render.localized(base, lo, hi, 3, times(era)),
        era=stretch(era),
        era_smooth=constrained(stretch(era), lo, hi, times(era), adjacent),
        hindsight=render.localized(base, lo, hi, 3, known),
    )
    for name, x in models.items():
        if name not in ("forest", "daylight"):
            np.testing.assert_allclose(x.min(1), lo.ravel(), atol=1e-12, rtol=0)
            np.testing.assert_allclose(x.max(1), hi.ravel(), atol=1e-12, rtol=0)
    return models


def metrics(x, y):
    low, high = y == y.min(1, keepdims=True), y == y.max(1, keepdims=True)
    row = np.arange(len(x))
    l, h = x.argmin(1), x.argmax(1)
    dl, dh = distances(low)[row, l], distances(high)[row, h]
    reverse = 23 - high[:, ::-1].argmax(1) < low.argmax(1)
    early = 23 - low[:, ::-1].argmax(1) < high.argmax(1)
    cross = np.diff(x <= 0, axis=1)
    obs_cross = np.diff(y <= 0, axis=1)
    common = cross.any(1) & obs_cross.any(1)
    first = abs(cross.argmax(1) - obs_cross.argmax(1))
    return dict(
        low_h=dl.mean(),
        high_h=dh.mean(),
        low_over6=(dl > 6).sum(),
        high_over6=(dh > 6).sum(),
        low_within2=(dl <= 2).mean() * 100,
        high_within2=(dh <= 2).mean() * 100,
        reversed_days=reverse.sum(),
        reversed_hits=((h < l) & reverse).sum(),
        order_hits=(((h < l) & reverse) | ((l < h) & early)).sum(),
        order_days=(reverse | early).sum(),
        boundary=(~low[:, 1:-1].any(1) | ~high[:, 1:-1].any(1)).sum(),
        first_cross_h=first[common].mean(),
        both_cross=common.sum(),
    )


def run(tmp):
    a, obs = render.load(tmp)
    models = profiles(tmp, a)
    errors = {}

    def extra(name, x, y, b, code):
        if code == "ALL":
            wet = b.wet & b.tmpc.between(-3, 5)
            reported = wet & b.phase.notna()
            g = b[reported]
            errors[name] = dict(
                air_c=abs(b.air - b.tmpc)[wet],
                accuracy_pp=100 * ((g.H4_snow >= 0.5) == g.phase).astype(int),
            )
        return metrics(x, y)

    scores, records = render.summarize(tmp, a, obs, models, extra)
    # Exact first occurrences before temperature rounding for the chart.
    for i, record in enumerate(records):
        record["times"] = {
            k: [int(x[i].argmin()), int(x[i].argmax())] for k, x in models.items()
        }
    old = pd.read_csv(HERE.parent / "localized/scores.csv")
    subset = old[old.method.isin(models)]
    pd.testing.assert_frame_equal(
        scores.iloc[: len(subset)][old.columns],
        subset.reset_index(drop=True),
        check_dtype=False,
        atol=1e-8,
        rtol=1e-8,
    )
    scores.to_csv(HERE / "scores.csv", index=False, float_format="%.10g")
    rows = []
    for control in ("local3", "daylight", "era_time", "era"):
        for method in models:
            if (
                method == control
                or (control == "era_time" and method != "era")
                or (control == "era" and method != "era_smooth")
            ):
                continue
            for key, values in errors[method].items():
                delta = values - errors[control][key]
                rows.append(
                    compare(
                        "airport", key, a.day.loc[delta.index], control, method, delta
                    )
                )
                if method in ("era", "era_smooth") and control == "daylight":
                    subset = delta[a.station.loc[delta.index] != "BTV"]
                    rows.append(
                        compare(
                            "without_BTV",
                            key,
                            a.day.loc[subset.index],
                            control,
                            method,
                            subset,
                        )
                    )
    pd.DataFrame(rows).to_csv(HERE / "paired.csv", index=False, float_format="%.8g")
    (tmp / "timing.json").write_text(
        json.dumps(
            dict(
                names=render.NAMES,
                scores=json.loads(scores.to_json(orient="records")),
                days=records,
            ),
            separators=(",", ":"),
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
