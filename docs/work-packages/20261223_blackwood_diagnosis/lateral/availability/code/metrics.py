"""Use the original observed daily, suspended-load and flood selection rules."""

import numpy as np
import pandas as pd
from common import (
    DATES,
    DAY,
    SCORED,
    SPRING,
    cal,
    center,
    flow,
    lat,
    models,
    run,
    save,
    work,
)
from floods import observed_events
from score import observations, sediment

gauge, loads, event, windows = observations()
q = pd.read_csv(
    SPRING / "outlet.csv", engine="pyarrow", parse_dates=["date"], index_col="date"
)[["obs", "F", "S", "D", "flag", "estimated"]].rename(columns={"D": "D10", "S": "S10"})
assert SCORED.equals(q.index)
np.testing.assert_allclose(q.obs, gauge.mean_m3_s, rtol=1e-12)
selected = models
summary = []
sed = []
sedevents = []
flood = []
peaks = {}
mass = {}
for m in selected:
    f = (
        cal / "native/p100_t0.csv"
        if m == "F"
        else work / "verified" / m / "full" / (run(m).name + ".csv")
    )
    r = pd.read_csv(f, engine="pyarrow", parse_dates=["date"], index_col="date")
    assert r.index.equals(DATES)
    v = r.volume_m3.loc[SCORED] / DAY
    if m in q:
        np.testing.assert_allclose(q[m], v, rtol=1e-11)
    q[m] = v
    peaks[m] = r.peak_m3_s.loc[SCORED]
    mass[m] = r.export_kg.loc[SCORED]
    s, w = sediment(mass[m].loc[loads.index], loads, event, windows)
    sed.append(dict(model=m, **s))
    sedevents.append(w.assign(model=m))
    for label, series in [
        ("annual", q.obs),
        ("Apr-Jul", q.obs[q.index.month.isin([4, 5, 6, 7])]),
    ]:
        at = observed_events(series)
        flood.append(
            pd.DataFrame(
                {
                    "period": label,
                    "model": m,
                    "rank": np.arange(1, 51),
                    "date": at,
                    "obs": q.obs.loc[at].values,
                    "sim": v.rolling(3, center=True).max().loc[at].values,
                    "obs_7d_m3": q.obs.rolling(7, center=True).sum().loc[at].values
                    * DAY,
                    "sim_7d_m3": v.rolling(7, center=True).sum().loc[at].values * DAY,
                }
            )
        )
save(pd.DataFrame(sed), "sediment")
save(pd.concat(sedevents), "sediment-events")
save(q, "discharge", True)
# Keep the actual day and its neighbors distinct from the peak within one day.
panels = []
for date in pd.to_datetime(["1997-01-01", "2005-05-19", "2005-12-31", "2017-01-08"]):
    days = pd.date_range(date - pd.Timedelta(days=3), date + pd.Timedelta(days=3))
    for m in selected:
        panels.append(
            pd.DataFrame(
                {
                    "event": date,
                    "date": days,
                    "model": m,
                    "observed_m3_s": q.obs.loc[days],
                    "sim_m3_s": q[m].loc[days],
                    "sim_peak_m3_s": peaks[m].loc[days],
                }
            )
        )
save(pd.concat(panels), "outlet-events")
save(pd.DataFrame(peaks), "peaks", True)
save(pd.DataFrame(mass).loc[loads.index].assign(suspended_kg=loads), "loads", True)
flood = pd.concat(flood)
assert not flood.isna().any().any()
save(flood, "events")
brief = []
for n in [20, 50]:
    for (period, m), z in flood[flood["rank"] <= n].groupby(["period", "model"]):
        brief.append(
            {
                "period": period,
                "model": m,
                "n": n,
                "peak_daily_bias_pct": 100 * (z.sim.sum() / z.obs.sum() - 1),
                "seven_day_bias_pct": 100 * (z.sim_7d_m3.sum() / z.obs_7d_m3.sum() - 1),
            }
        )
save(pd.DataFrame(brief), "floods")
yr = []
diff = []
blk = q.groupby(q.index.year)
spring = q[q.index.month.isin([4, 5, 6, 7])]
for y, r in spring.groupby(spring.index.year):
    z = blk.get_group(y)
    for m in selected:
        yr.append(
            {
                "year": y,
                "model": m,
                "lag_d": center(r[m]) - center(r.obs),
                "sse": ((r[m] - r.obs) ** 2).sum(),
                "annual_sse": ((z[m] - z.obs) ** 2).sum(),
                "volume_m3": r[m].sum() * DAY,
                "obs_m3": r.obs.sum() * DAY,
            }
        )
yr = pd.DataFrame(yr)
save(yr, "years")
pairs = [
    ("S10", "S25"),
    ("D10", "D25"),
    ("D10", "C10"),
    ("D25", "C25"),
    ("C10", "C25"),
    ("D10", "C25"),
]
for label, z in [
    ("annual", q),
    ("Apr-Jul", spring),
    ("Apr-Jul-clean", spring[~(spring.flag | spring.estimated)]),
    ("Apr-May", q[q.index.month.isin([4, 5])]),
    ("Jun-Jul", q[q.index.month.isin([6, 7])]),
    ("Nov-Dec", q[q.index.month.isin([11, 12])]),
    ("no-Oct2021", q[~((q.index.year == 2021) & (q.index.month == 10))]),
    ("monthly", q.resample("MS")[["obs", *selected]].mean()),
]:
    for m in selected:
        summary.append(
            dict(
                period=label,
                model=m,
                n=len(z),
                **flow(z[m], z.obs),
                sse=((z[m] - z.obs) ** 2).sum(),
                volume_m3=z[m].sum() * DAY if label != "monthly" else None,
                spring_lag_d=yr[yr.model == m].lag_d.mean()
                if label == "Apr-Jul"
                else None,
            )
        )
    for a, b in pairs:
        v = z[b] - z[a]
        dt = v.abs().idxmax()
        delta = (z[b] - z.obs) ** 2 - (z[a] - z.obs) ** 2
        diff.append(
            {
                "period": label,
                "old": a,
                "new": b,
                "date": dt,
                "observed": z.obs.at[dt],
                "old_m3_s": z[a].at[dt],
                "new_m3_s": z[b].at[dt],
                "delta_m3_s": v.at[dt],
                "delta_volume_m3": v.sum() * DAY if label != "monthly" else None,
                "better_years": int((delta.groupby(delta.index.year).sum() < 0).sum()),
                "total_sse_delta": delta.sum(),
            }
        )
scores = pd.DataFrame(summary)
save(scores, "scores")
save(pd.DataFrame(diff), "differences")
# Check independent reconstruction against archived daily scores.
ref = pd.read_csv(lat / "scores.csv")
for m, k in zip(selected[:5], ["F", "S", "K25", "D", "D25"]):
    for period in ["annual", "Apr-Jul", "Nov-Dec"]:
        fv = ["nse", "kge", "bias_pct"]
        np.testing.assert_allclose(
            scores[(scores.period == period) & (scores.model == m)][fv],
            ref[(ref.period == period) & (ref.model == k)][fv],
            rtol=1e-10,
        )
print(
    scores[scores.period.isin(["annual", "Apr-Jul", "Nov-Dec"])][
        ["period", "model", "nse", "kge", "bias_pct", "spring_lag_d"]
    ]
    .round(5)
    .to_string(index=False)
)
