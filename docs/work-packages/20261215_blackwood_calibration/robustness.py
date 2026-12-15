"""Check training-year sensitivity and diagnostic partitions of the fixed replay."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from route import grid, name

work = Path(sys.argv[1])
out = work / "report"
d = pd.read_csv(work / "inputs.csv", index_col="date", parse_dates=["date"])
v = pd.read_csv(work / "daily_daily.csv", index_col="date", parse_dates=["date"])
assert d.index.equals(v.index)
fit = d.loc["1982":"1985"]
test = d.loc["1986":"1992-09-29"]
picks = (work / "daily_selection.txt").read_text().splitlines()
ref = name(1, 19)
metrics = pd.read_csv(out / "daily_scores.csv")
pairs = [name(k, s) for k, s in grid() if k > 0]
meta = metrics.query("period=='fit'").set_index("trial")
rows = []


def summarize(days, simulations):
    obs = days.obs_kg
    wet = days.event > 0
    slow = ~wet & (days.surface_m3 == 0)
    flow = simulations.loc[days.index]
    event_ratio = (
        flow[wet].groupby(days.event).sum().div(obs[wet].groupby(days.event).sum(), axis=0)
    )
    assert (event_ratio > 0).all().all()
    med = np.log(event_ratio).abs().median()
    hits = ((event_ratio >= 0.5) & (event_ratio <= 1.5)).sum()
    slow_ratio = flow[slow].sum() / obs[slow].sum()
    total_ratio = flow.sum() / obs.sum()
    objective = (med + np.log(slow_ratio).abs() + np.log(total_ratio).abs()) / 3
    return pd.DataFrame(
        {
            "objective": objective,
            "hits": hits,
            "median_log": med,
            "slow_ratio": slow_ratio,
            "all_ratio": total_ratio,
        }
    )


# Use only the original positive grid. Refined pairs used all four training years.
for year in [None, 1982, 1983, 1984, 1985]:
    keep = fit if year is None else fit[fit.index.year != year]
    hold = test if year is None else fit[fit.index.year == year]
    assert not (set(keep.event) & set(hold.event) - {0})
    train = summarize(keep, v[pairs])
    check = summarize(hold, v[pairs])
    if year is None:
        np.testing.assert_allclose(train.objective, meta.loc[pairs].objective, rtol=1e-10)
    train["distance"] = abs(np.log(meta.loc[pairs].K / 1e-6)) + abs(
        np.log(meta.loc[pairs].shear_Pa / 19)
    )
    selected = train.sort_values(
        ["objective", "hits", "distance"], ascending=[True, False, True]
    ).index[0]
    for case in [selected, ref]:
        rows.append(
            dict(
                held_out=year or "1986-92",
                trial=case,
                picked=case == selected,
                fit_error=train.objective[case],
                held_events=hold.event.nunique() - 1,
                **check.loc[case].to_dict(),
            )
        )
pd.DataFrame(rows).to_csv(out / "stability.csv", index=False, float_format="%.12g")

# Reconstruct the 95th-percentile threshold inside the training years only.
# Keep the original observation mask for the primary comparison across studies.
hot = fit.obs_kg >= fit.obs_kg.quantile(0.95)
span = hot.rolling(3, center=True, min_periods=1).max().astype(bool)
early = fit.copy()
early["event"] = (span & ~span.shift(fill_value=False)).cumsum().where(span, 0)
study = []
for label, days in [("original", fit), ("training_only", early)]:
    a = summarize(days, v.drop(columns=name(0, 19)))
    for trial, values in a.iterrows():
        study.append(
            dict(windows=label, events=days.event.nunique() - 1, trial=trial, **values.to_dict())
        )
pd.DataFrame(study).to_csv(out / "windows.csv", index=False, float_format="%.12g")

# How much load entered from the hills, and how much was exported with K disabled?
rows, largest = [], []
for label, days in [("fit", fit), ("test", test)]:
    wet = days.event > 0
    outside = ~wet
    slow = outside & (days.surface_m3 == 0)
    high = days[wet].groupby("event").obs_kg.sum().nlargest(2).index
    big = days.event.isin(high)
    masks = {
        "two largest": big,
        "other events": wet & ~big,
        "outside without surface runoff": slow,
        "outside runoff without hill sediment": outside & ~slow & (days.hills_kg == 0),
        "outside with hill sediment": outside & (days.hills_kg > 0),
    }
    assert (sum(mask.astype(int) for mask in masks.values()) == 1).all()
    loads = v.loc[days.index]
    for group, mask in masks.items():
        x = days[mask]
        rows.append(
            dict(
                period=label,
                group=group,
                days=len(x),
                obs_kg=x.obs_kg.sum(),
                hills_kg=x.hills_kg.sum(),
                **{t: loads.loc[mask, t].sum() for t in [ref, *picks, name(0, 19)]},
            )
        )
    for day in loads.loc[outside, picks[0]].nlargest(10).index:
        largest.append(
            dict(
                period=label,
                date=day.date(),
                **days.loc[day].to_dict(),
                **{t: loads.loc[day, t] for t in [ref, *picks, name(0, 19)]},
            )
        )
pd.DataFrame(rows).to_csv(out / "partition.csv", index=False, float_format="%.12g")
pd.DataFrame(largest).to_csv(out / "outside.csv", index=False, float_format="%.12g")
