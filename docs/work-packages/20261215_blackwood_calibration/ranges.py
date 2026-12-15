"""Per-event range across all screened channel parameters with fixed forcing."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from route import HERE

work = Path(sys.argv[1])
out = work / "report"
events = pd.read_csv(HERE.parent / "20261215_interval_channel/events.csv")
water = {}
for mode in ["daily", "widths"]:
    a = pd.read_csv(work / mode / "k1_s19/routed/water_events.csv")
    a.index = pd.date_range("1980-01-01", "1992-12-31")
    water[mode] = a.volume_m3
tables = []
for mode in ["daily", "widths", "armoring", "hourly"]:
    df = pd.read_csv(out / f"{mode}_events.csv")
    df["case"] = mode + "/" + df.trial
    tables.append(df)
trials = pd.concat(tables, ignore_index=True)
rows = []
for e in events.itertuples():
    a = trials[trials.event == e.event].set_index("case")
    assert len(a) == 104 and a.index.is_unique
    np.testing.assert_allclose(a.obs_kg, e.obs_kg, rtol=1e-11)
    low, high = a.sim_kg.idxmin(), a.sim_kg.idxmax()
    daily = water["daily"].loc[e.start : e.end].sum()
    np.testing.assert_allclose(daily, e.sim_m3, rtol=1e-11)
    rows.append(
        {
            "event": e.event,
            "period": e.period,
            "start": e.start,
            "end": e.end,
            "observed_m3": e.obs_m3,
            "archived_m3": daily,
            "corrected_m3": water["widths"].loc[e.start : e.end].sum(),
            "observed_kg": e.obs_kg,
            "hills_kg": e.hills_kg,
            "min_case": low,
            "min_kg": a.sim_kg[low],
            "min_ratio": a.ratio[low],
            "max_case": high,
            "max_kg": a.sim_kg[high],
            "max_ratio": a.ratio[high],
            "hits": a.hit.sum(),
            "low": (a.ratio < 0.5).sum(),
            "high": (a.ratio > 1.5).sum(),
        }
    )
pd.DataFrame(rows).to_csv(out / "ranges.csv", index=False, float_format="%.12g")
