"""Reconstruct published coefficients and event results independently."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
d = pd.read_csv(root / "daily.csv", index_col="date", parse_dates=["date"])
k = pd.read_csv(root / "coefficients.csv")
s = pd.read_csv(root / "scores.csv")
ev = pd.read_csv(root / "events.csv", parse_dates=["start", "end"])
assert d.index.equals(pd.date_range("1980", "1992-12-31"))
assert len(s) == 18 and len(ev) == 324 and len(k) == 306
for name in s.trial.unique():
    np.testing.assert_allclose(
        k[name] @ k.length_m / k.length_m.sum(), 1e-6, rtol=1e-12, atol=0
    )
    if name != "uniform":
        family, direction, size = name.split("_")
        x = k.strahler_order if family == "order" else k.fixed_areaup_m2
        by_x = k.groupby(x)[name]
        assert by_x.nunique().max() == 1
        curve = by_x.first()
        assert (
            curve.is_monotonic_decreasing
            if direction == "down"
            else curve.is_monotonic_increasing
        )
        np.testing.assert_allclose(
            curve.max() / curve.min(), 10 if size == "full" else np.sqrt(10), rtol=1e-12
        )
    for r in s[s.trial == name].itertuples():
        a = d.loc["1982":"1985"] if r.period == "fit" else d.loc["1986":"1992-09-29"]
        observed = a[a.event > 0].groupby("event").obs_kg.sum()
        sim = a[a.event > 0].groupby("event")[name].sum()
        rows = ev[(ev.trial == name) & (ev.period == r.period)].set_index("event")
        assert rows.index.equals(sim.index)
        np.testing.assert_allclose(sim, rows.export_kg, rtol=2e-11, atol=0)
        assert (sim / observed).between(0.5, 1.5).equals(rows.hit)
        assert rows.hit.sum() == r.hits
        np.testing.assert_allclose(
            [sim.sum(), observed.sum(), a[name].sum()],
            [r.event_kg, r.obs_event_kg, r.all_kg],
            rtol=2e-11,
            atol=0,
        )
        if r.period == "test":
            np.testing.assert_allclose(
                a.loc[a.group == "no_runoff", name].sum(),
                r.quiet_kg,
                rtol=2e-11,
                atol=0,
            )
print(
    "Verified 306 coefficient assignments per trial, 324 event records and 18 period summaries"
)
