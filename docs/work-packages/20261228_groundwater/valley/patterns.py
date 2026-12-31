"""Count events in each series independently. All loads here are metric tonnes."""

from pathlib import Path

import numpy as np
import pandas as pd
from pilot import SED


def save(frame, dest):
    frame.to_csv(dest, index=False, float_format="%.12g")


def clusters(y, limit, clear):
    ix = np.flatnonzero(y > limit)
    if not ix.size:
        return []
    # A single low day has index difference 2. With two clear days it stays inside.
    return [
        (int(x[0]), int(x[-1]))
        for x in np.split(ix, np.flatnonzero(np.diff(ix) > clear) + 1)
    ]


def analyze(daily, out):
    assert clusters(np.array([0, 2, 1, 2, 0, 0, 2]), 1, 2) == [(1, 3), (6, 6)]
    assert clusters(np.zeros(3), 1, 1) == []
    assert np.all(np.diff(daily.index) == np.timedelta64(1, "D"))
    events = []
    stats = []
    duration = []
    annual = []
    yrs = len(daily) / 365.2425
    obs = daily.observed.to_numpy()
    for run, values in daily.items():
        y = values.to_numpy()
        assert np.isfinite(y).all() and y.min() >= 0
        for t in [1, 10, 100, 1000]:
            duration.append(
                {
                    "run": run,
                    "t_day": t,
                    "days": (y >= t).sum(),
                    "days_year": (y >= t).sum() / yrs,
                    "load_t": y[y >= t].sum(),
                }
            )
        for yr, g in values.groupby(values.index.year):
            annual.append(
                {
                    "run": run,
                    "year": yr,
                    "days": len(g),
                    "sum_t": g.sum(),
                    "peak_t_day": g.max(),
                    "above_100": (g >= 100).sum(),
                }
            )
        for pct in [90, 95, 99]:
            limit = np.percentile(obs, pct)
            for gap in [1, 2, 3]:
                a = []
                for lo, hi in clusters(y, limit, gap):
                    sub = y[lo : hi + 1]
                    peak = daily.index[lo + sub.argmax()]
                    record = {
                        "run": run,
                        "pct": pct,
                        "clear": gap,
                        "start": daily.index[lo].date(),
                        "end": daily.index[hi].date(),
                        "peak": peak.date(),
                        "month": peak.month,
                        "days": len(sub),
                        "mass_t": sub.sum(),
                        "max_t_day": sub.max(),
                    }
                    a.append(record)
                    events.append(record)

                def q(col, p, a=a):
                    return np.percentile([r[col] for r in a], p) if a else np.nan

                mass = sum(r["mass_t"] for r in a)
                assert mass <= y.sum() * (1 + 1e-12)
                stats.append(
                    {
                        "run": run,
                        "pct": pct,
                        "clear": gap,
                        "limit_t_day": limit,
                        "events": len(a),
                        "events_year": len(a) / yrs,
                        "total_t": y.sum(),
                        "event_t": mass,
                        "other_t": y.sum() - mass,
                        "median_t": q("mass_t", 50),
                        "p90_t": q("mass_t", 90),
                        "max_t": q("mass_t", 100),
                        "median_days": q("days", 50),
                        "peak_t_day": y.max(),
                        "above_100t": sum(r["mass_t"] >= 100 for r in a),
                        "above_500t": sum(r["mass_t"] >= 500 for r in a),
                        "above_1000t": sum(r["mass_t"] >= 1000 for r in a),
                        "spring_peaks": sum(4 <= r["month"] <= 6 for r in a),
                        "winter_peaks": sum(r["month"] in [12, 1, 2] for r in a),
                        "peak10_pct": 100 * np.sort(y)[-10:].sum() / y.sum(),
                        "apr_jun_pct": 100
                        * y[(daily.index.month >= 4) & (daily.index.month <= 6)].sum()
                        / y.sum(),
                    }
                )
    for file, rows in [
        ("events", events),
        ("patterns", stats),
        ("duration", duration),
        ("annual", annual),
    ]:
        save(pd.DataFrame(rows), out / (file + ".csv"))


def loads():
    data = pd.read_csv(
        SED / "fit/results/loads.csv", parse_dates=["date"], index_col="date"
    )
    assert len(data) == 3925
    return data.drop(columns="event") / 1000


if __name__ == "__main__":
    import sys

    analyze(loads(), Path(sys.argv[1]))
