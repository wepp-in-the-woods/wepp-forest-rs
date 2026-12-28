"""Recalculate the channel calibration directly from committed daily loads."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from baseline import score


def evaluate(name, sim, obs, ids, windows):
    assert sim.index.equals(obs.index) and sim.ge(0).all() and np.isfinite(sim).all()
    stats, detail = score.sediment(sim, obs, ids, windows)
    detail["run"] = name
    for i, r in detail.iterrows():
        m = sim.loc[r.start : r.end]
        o = obs.loc[m.index]
        detail.loc[i, "modeled_peak"] = str(m.idxmax().date())
        detail.loc[i, "observed_peak"] = str(o.idxmax().date())
        detail.loc[i, "lag_days"] = (m.idxmax() - o.idxmax()).days
    with np.errstate(divide="ignore"):
        window_error = np.abs(np.log(detail.ratio)).mean()
        events_error = abs(np.log(stats["sim_events_t"] / stats["obs_events_t"]))
        outside_error = abs(np.log(stats["sim_outside_t"] / stats["obs_outside_t"]))
    record = {
        "run": name,
        "objective": (window_error + events_error + outside_error) / 3,
        "window_error": window_error,
        "events_error": events_error,
        "outside_error": outside_error,
        **stats,
        "outside_bias_pct": 100 * (stats["sim_outside_t"] / stats["obs_outside_t"] - 1),
        "daily_nse": 1 - ((sim - obs) ** 2).sum() / ((obs - obs.mean()) ** 2).sum(),
        "daily_r": sim.corr(obs),
        "peak_within_day": int((detail.lag_days.abs() <= 1).sum()),
        "median_abs_lag_days": detail.lag_days.abs().median(),
        "median_ratio": detail.ratio.median(),
        "outside_days": int((ids == 0).sum()),
    }
    for group, mask in [
        ("early", detail.event <= 19),
        ("late", detail.event > 19),
        ("floods", detail.event.isin([22, 23])),
        ("others", ~detail.event.isin([22, 23])),
    ]:
        x = detail.loc[mask]
        record[group + "_t"] = x.modeled_kg.sum() / 1000
        record[group + "_obs_t"] = x.observed_kg.sum() / 1000
        record[group + "_hit"] = int((x.band == "hit").sum())
    return record, detail


def save(table, name):
    table.to_csv(name, index=False, float_format="%.12g")


def main(data, out):
    out.mkdir(exist_ok=True)
    _, obs, ids, windows = score.observations()
    daily = pd.read_csv(
        data / "daily.csv", parse_dates=["date"], index_col="date", engine="pyarrow"
    )
    np.testing.assert_allclose(daily.observed, obs, rtol=1e-13)
    np.testing.assert_array_equal(daily.event, ids)
    assert daily.index.equals(obs.index)
    rows = []
    events = []
    timing = []
    for key in daily.drop(columns=["event", "observed"]):
        item, detail = evaluate(key, daily[key], obs, ids, windows)
        rows.append(item)
        events.append(detail)
        for pad in [0, 1, 3, 7]:
            # Widen the union in both directions and count each date only once.
            mask = (
                ids.gt(0).rolling(2 * pad + 1, center=True, min_periods=1).max().eq(1)
            )
            sim = daily[key]
            inside = sim[mask].sum()
            outside = sim[~mask].sum()
            target = obs[mask].sum()
            other = obs[~mask].sum()
            timing.append(
                {
                    "run": key,
                    "pad_days": pad,
                    "days_in_union": int(mask.sum()),
                    "obs_inside_t": target / 1000,
                    "sim_inside_t": inside / 1000,
                    "obs_outside_t": other / 1000,
                    "sim_outside_t": outside / 1000,
                    "obs_share_pct": 100 * target / obs.sum(),
                    "sim_share_pct": 100 * inside / sim.sum(),
                    "storm_to_other_relative_ratio": (inside / outside)
                    / (target / other),
                }
            )
    save(pd.DataFrame(timing), out / "timing.csv")
    save(pd.DataFrame(rows), out / "scores.csv")
    save(pd.concat(events), out / "events.csv")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
