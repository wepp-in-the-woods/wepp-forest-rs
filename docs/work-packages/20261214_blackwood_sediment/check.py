"""Reconstruct observed events, verify scores and partition the validation mass."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
daily = pd.read_csv(root / "daily.csv", index_col="date", parse_dates=["date"])
events = pd.read_csv(root / "events.csv", parse_dates=["start", "end"])
scores = pd.read_csv(root / "scores.csv")
assert daily.index.equals(pd.date_range("1980-01-01", "1992-12-31"))
d = daily.loc["1982-01-01":"1992-09-29"]
assert np.isfinite(d.values).all() and (d.values >= 0).all()
high = d.obs_kg >= np.percentile(d.obs_kg, 95)
padded = high.rolling(3, center=True, min_periods=1).max().astype(bool)
ids = (padded & ~padded.shift(fill_value=False)).cumsum().where(padded, 0)
assert ids.max() == 36


# Evidence files store 12 significant digits. Allow rounding in both tables.
def same(a, b):
    np.testing.assert_allclose(a, b, rtol=2e-11, atol=0)


for r in scores.itertuples():
    group = events[
        (events.flow == r.flow) & (events.pa == r.pa) & (events.period == r.period)
    ]
    expected = range(1, 20) if r.period == "fit" else range(20, 37)
    assert list(group.event) == list(expected) and len(group) == r.events
    col = f"{r.flow}_{r.pa}_kg"
    for e in group.itertuples():
        part = d[ids == e.event]
        assert (part.index[0], part.index[-1]) == (e.start, e.end)
        same(part.obs_kg.sum(), e.obs_kg)
        same(part[r.flow + "_hills_kg"].sum(), e.hills_kg)
        same(e.net_channel_kg + e.hills_kg, e.export_kg)
        if col in d:
            same(part[col].sum(), e.export_kg)
    ratio = group.export_kg / group.obs_kg
    assert np.array_equal(ratio.between(0.5, 1.5), group.hit)
    assert (r.hits, r.low, r.high) == (
        group.hit.sum(),
        (ratio < 0.5).sum(),
        (ratio > 1.5).sum(),
    )
    same(group.export_kg.sum(), r.export_kg)
    same(np.median(abs(np.log(ratio))), r.median_abs_log_ratio)
    interval = d.loc[:"1985"] if r.period == "fit" else d.loc["1986":]
    same(interval.obs_kg.sum(), r.all_obs_kg)
    if col in d:
        same(interval[col].sum(), r.all_export_kg)

rows = []
v = d.loc["1986":]
assert len(v) == 2464
event = ids.loc[v.index]
largest = v.obs_kg[event > 0].groupby(event).sum().nlargest(2).index
for flow, grid in scores.query("period=='fit'").groupby("flow"):
    if len(grid) == 6:
        winner = min(
            grid.itertuples(),
            key=lambda t: (-t.hits, t.median_abs_log_ratio, abs(t.pa - 19)),
        )
        choices = scores[(scores.flow == flow) & scores.selected]
        assert len(choices) == 2 and choices.pa.eq(winner.pa).all()
for r in scores.query("period=='test'").itertuples():
    hills = v[r.flow + "_hills_kg"]
    export = v[f"{r.flow}_{r.pa}_kg"]
    runoff = v[r.flow + "_surface_m3"]
    parts = {
        "largest_two": event.isin(largest),
        "other_events": (event > 0) & ~event.isin(largest),
        "outside_no_runoff": (event == 0) & (runoff == 0),
        "outside_runoff_no_sediment": (event == 0) & (runoff > 0) & (hills == 0),
        "outside_positive_input": (event == 0) & (hills > 0),
    }
    assert (sum(parts.values()) == 1).all()
    for name, mask in parts.items():
        rows.append(
            {
                "flow": r.flow,
                "pa": r.pa,
                "group": name,
                "days": mask.sum(),
                "obs_m3": v.obs_q[mask].sum() * 86400,
                "sim_m3": v[r.flow + "_q"][mask].sum() * 86400,
                "obs_kg": v.obs_kg[mask].sum(),
                "hills_kg": hills[mask].sum(),
                "net_channel_kg": (export[mask] - hills[mask]).sum(),
                "export_kg": export[mask].sum(),
            }
        )
pd.DataFrame(rows).to_csv(root / "partition.csv", index=False, float_format="%.12g")
print(
    "Verified 36 windows, training selections, event scores and validation partitions."
)

# Test whether the excess persists when simulated discharge is also low.
quiet = v[(event == 0) & (v.rock25_surface_m3 == 0) & (v.rock25_q <= v.obs_q)]
for pa in (19, 10):
    kg = quiet[f"rock25_{pa}_kg"]
    print(
        f"{pa} Pa, zero hillslope runoff and Q ≤ observed outside events: "
        f"{(kg > quiet.obs_kg).sum()}/{len(kg)} over observed, "
        f"{kg.sum() / 1000:.1f} vs {quiet.obs_kg.sum() / 1000:.1f} tonnes. "
        f"Maximum modeled export on {kg.idxmax().date()}."
    )
