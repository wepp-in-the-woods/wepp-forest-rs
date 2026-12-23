"""Score the routed cases on the calibrated S12 event calendar."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import HERE, MODES, digest

sys.path.insert(0, str(HERE.parent))
from study import CAL, DATES, EVENT, ND, S8, calendar, dated, write

sys.path[:0] = [str(HERE.parents[1] / "spring"), str(S8)]
from audit import trial_outlet
from score import flow

archive, scratch, dest = map(Path, sys.argv[1:])
work = scratch / "full"
model = archive / "P25/full/model"
if not (work / "model").exists():
    (work / "model").symlink_to(model.resolve())
assert digest(work / "model") == digest(model)
audits = [trial_outlet(scratch, mode) for mode in MODES]
write(pd.DataFrame(audits), dest, "budgets")
cal, _ = calendar(archive)
q = dated(CAL / "daily.csv")
dates = q.index
events = dated(CAL / "events.csv").query('model=="D" and pool=="all" and rank<=20')
assert len(events) == 20
windows = {
    "daily": dates,
    "Nov-Dec": ND,
    "outside": ND[~cal.obs20],
    "peak": ND[cal.obs20],
    "Apr-Jul": dates[dates.month.isin([4, 5, 6, 7])],
    "event": EVENT,
    "following21": pd.date_range(EVENT[-1] + pd.Timedelta(days=1), periods=21),
}
rows, floods, examples = [], [], []
for mode in ("reference", *MODES):
    path = (
        archive / "P25/full/distributed.csv"
        if mode == "reference"
        else work / f"{mode}.csv"
    )
    data = dated(path)
    assert data.index.equals(DATES)
    sim = data.volume_m3.loc[dates] / 86400
    if mode == "reference":
        np.testing.assert_allclose(sim, q.D, rtol=1e-10)
        ref = sim
    for name, window in windows.items():
        x, y = sim.loc[window], q.obs.loc[window]
        delta = x - ref.loc[window]
        day = delta.abs().idxmax()
        rows.append(
            dict(
                mode=mode,
                period=name,
                n=len(x),
                **flow(x, y),
                observed_m3=y.sum() * 86400,
                total_m3=x.sum() * 86400,
                excess_m3=(x - y).sum() * 86400,
                delta_m3=delta.sum() * 86400,
                largest_date=day.date(),
                reference_m3_s=ref.at[day],
                trial_m3_s=x.at[day],
                delta_m3_s=delta.at[day],
                export_kg=data.export_kg.loc[window].sum(),
            )
        )
    peak = sim.rolling(3, center=True).max().loc[events.index]
    week = sim.rolling(7, center=True).sum().loc[events.index] * 86400
    if mode == "reference":
        np.testing.assert_allclose(peak, events.max_day_m3_s)
        np.testing.assert_allclose(week, events.sim_7d_m3)
    floods.append(
        {
            "mode": mode,
            "peak_daily_bias_pct": 100 * (peak.sum() / events.obs_m3_s.sum() - 1),
            "seven_day_bias_pct": 100 * (week.sum() / events.obs_7d_m3.sum() - 1),
        }
    )
    for day in events.index.union(EVENT):
        examples.append(
            {
                "mode": mode,
                "date": day.date(),
                "observed_m3_s": q.obs.at[day],
                "daily_m3_s": sim.at[day],
                "instantaneous_m3_s": data.at[day, "peak_m3_s"],
            }
        )
write(pd.DataFrame(rows), dest, "scores")
write(pd.DataFrame(floods), dest, "floods")
write(pd.DataFrame(examples), dest, "events")
