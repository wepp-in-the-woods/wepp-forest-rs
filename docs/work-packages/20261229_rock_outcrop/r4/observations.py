"""Reconstruct the fixed observation masks, flood dates and archived daily comparisons."""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
R0 = HERE.parent / "r0/results"
AREA = pd.read_csv(R0 / "ofes.csv").area_m2.sum()
MM = 1000 / AREA
DAY = 86400


def bias(x, y):
    return 100 * (np.sum(y) / np.sum(x) - 1)


def observations():
    history = pd.read_csv(R0 / "daily.csv", index_col="date", parse_dates=["date"])
    assert history.index.equals(pd.date_range("1980-01-01", "2003-12-31"))
    valid = history.loc["1982":"2003-09-29"]
    assert history.index[history.use].equals(valid.index)
    assert (
        valid.obs.notna().all() and len(valid) == 7942 and valid.estimated.sum() == 304
    )
    frozen = pd.read_csv(
        R0 / "events.csv", parse_dates=["date", "first", "last"]
    ).set_index("date")
    events = []
    for pool, obs in [
        ("fit", valid.obs.loc[:"1994"]),
        ("validation", valid.obs.loc["1995":]),
    ]:
        dates = []
        for center in obs.iloc[3:-3].sort_values(ascending=False, kind="stable").index:
            if all(abs((center - d).days) >= 7 for d in dates):
                dates.append(center)
                span = pd.date_range(center - pd.Timedelta(days=3), periods=7)
                w = history.loc[span]
                events.append(
                    {
                        "date": center,
                        "pool": pool,
                        "rank": len(dates),
                        "first": span[0],
                        "last": span[-1],
                        "estimated": int(w.estimated.sum()),
                        "autumn": center.month in (10, 11),
                    }
                )
                if len(dates) == 50:
                    break
    events = pd.DataFrame(events).set_index("date").sort_index()
    pd.testing.assert_frame_equal(events, frozen[events.columns], check_dtype=False)
    assert events.index.to_series().diff().min().days >= 7 and events.autumn.sum() == 23
    prior = pd.read_csv(R0 / "event_fit.csv", parse_dates=["date"])
    for tag in prior.model.unique():
        new = fit(history, events, tag, history[tag])
        old = prior[prior.model == tag].set_index("date").sort_index()
        pd.testing.assert_frame_equal(
            new[old.columns], old, rtol=1e-9, atol=1e-9, check_dtype=False
        )
        if tag == "GW8":
            np.testing.assert_allclose(new.obs7 * MM, frozen.obs_mm, rtol=1e-9)
            np.testing.assert_allclose(new.sim7 * MM, frozen.gw8_mm, rtol=1e-9)
    return history, events


def fit(history, events, model, q):
    assert q.index.equals(history.index)
    rows = []
    for day, e in events.iterrows():
        obs = history.obs.loc[e["first"] : e["last"]].to_numpy()
        sim = q.loc[e["first"] : e["last"]].to_numpy()
        assert len(sim) == len(obs) == 7 and sim.sum() > 0 and obs[3] > 0
        lag = min(range(-1, 2), key=lambda j: (-sim[j + 3], abs(j)))
        best = sim[3 + lag]
        rows.append(
            dict(
                model=model,
                date=day,
                **e.to_dict(),
                obs=obs[3],
                same=sim[3],
                best=best,
                lag=lag,
                miss=best < obs[3] / 2,
                obs7=obs.sum() * DAY,
                sim7=sim.sum() * DAY,
                obs3=obs[4:].sum() * DAY,
                sim3=sim[4:].sum() * DAY,
                mae=abs(sim - obs).mean(),
                obs_days=sum(obs >= obs[3] / 2),
                sim_days=sum(sim >= obs[3] / 2),
                shape=0.5 * abs(obs / obs.sum() - sim / sim.sum()).sum(),
            )
        )
    return pd.DataFrame(rows).set_index("date")


def flood_scores(model, f):
    for label, w in [
        ("all", f),
        ("autumn", f[f.autumn]),
        ("other", f[~f.autumn]),
        ("autumn_no_flags", f[f.autumn & f.estimated.eq(0)]),
        ("fit", f[f.pool.eq("fit")]),
        ("validation", f[f.pool.eq("validation")]),
    ]:
        yield {
            "model": model,
            "group": label,
            "count": len(w),
            "estimated": w.estimated.sum(),
            "observed_mm": w.obs7.sum() * MM,
            "delivery_mm": w.sim7.sum() * MM,
            "volume_pct": bias(w.obs7, w.sim7),
            "median_abs_pct": 100 * abs(w.sim7 / w.obs7 - 1).median(),
            "same_pct": bias(w.obs, w.same),
            "best_pct": bias(w.obs, w.best),
            "on_day": w.lag.eq(0).sum(),
            "early": w.lag.lt(0).sum(),
            "late": w.lag.gt(0).sum(),
            "mae": w.mae.mean(),
            "misses": w.miss.sum(),
            "recession_pct": bias(w.obs3, w.sim3),
            "observed_days": w.obs_days.mean(),
            "sim_days": w.sim_days.mean(),
            "shape": w["shape"].mean(),
        }


def daily_scores(model, q, history):
    matched = history[history.use].copy()
    matched["q"] = q
    weeks = []
    for yr, g in matched[matched.index.month.isin([7, 8, 9])].groupby(lambda d: d.year):
        w = g[["obs", "q"]].rolling(7).mean().dropna()
        end = w.obs.idxmin()
        weeks.append(
            {
                "year": yr,
                "model": model,
                "last": end,
                "obs": w.at[end, "obs"],
                "sim": w.at[end, "q"],
                "estimated": int(g.estimated.rolling(7).sum().at[end]),
            }
        )
    w = pd.DataFrame(weeks)
    scores = []
    for sample, s in [("all", matched), ("no_flags", matched[matched.estimated.eq(0)])]:
        a, b = s.obs, s.q
        summer = s.index.month.isin([7, 8, 9])
        scores.append(
            {
                "model": model,
                "sample": sample,
                "n": len(s),
                "obs": a.mean(),
                "q": b.mean(),
                "nse": 1 - ((a - b) ** 2).sum() / ((a - a.mean()) ** 2).sum(),
                "kge": 1
                - np.linalg.norm(
                    [a.corr(b) - 1, b.std() / a.std() - 1, b.sum() / a.sum() - 1]
                ),
                "bias_pct": bias(a, b),
                "summer_pct": bias(a[summer], b[summer]),
            }
        )
    return scores, w


if __name__ == "__main__":
    h, e = observations()
    print(
        AREA,
        len(e),
        e[e.autumn].estimated.sum(),
        list(flood_scores("A", fit(h, e, "A", h.GW8)))[1],
    )
