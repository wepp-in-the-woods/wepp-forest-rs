"""Use gross detachment at the source so downstream reaches do not recount it."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

prior = Path(__file__).resolve().parents[1] / "20261214_blackwood_widths"
trace, work = map(Path, sys.argv[1:])
d = pd.read_csv(prior / "daily.csv", index_col=0, parse_dates=[0])
w = pd.read_csv(work / "coefficients.csv", index_col="wepp_id")
t = pd.read_csv(trace, header=None, usecols=[0, 1, 2, 19])
days = (pd.to_datetime(t[0].astype(str) + "-01-01") - d.index[0]).dt.days + t[1] - 1
keys = days * len(w) + t[2] - w.index.min()
assert np.bincount(keys).size == len(w) * len(d) and np.bincount(keys).min() == 1
mass = np.bincount(keys, weights=t[19]).reshape(len(d), len(w))
assert np.isfinite(mass).all() and mass.min() >= 0
budget = pd.read_csv(prior / "budget19.csv")
np.testing.assert_allclose(mass.sum(axis=1), budget.detached_kg, rtol=1e-11, atol=0)
training = (d.index.year >= 1982) & (d.index.year <= 1985)
groups = {
    "fit_quiet": training & (d.event == 0) & (d.rock25_surface_m3 == 0),
    "fit_events": training & (d.event != 0),
    "test_quiet": d.group == "no_runoff",
    "test_floods": d.group == "floods",
    "test_other_events": d.group == "other_events",
    "test_events": d.group.isin(["floods", "other_events"]),
}
a = w[["strahler_order", "fixed_areaup_m2"]].copy()
for name, mask in groups.items():
    a[name + "_kg"] = mass[mask].sum(axis=0)
a.to_csv(work / "sources.csv", float_format="%.12g")
print("Detachment shares by order (%)")
by_order = a.drop(columns="fixed_areaup_m2").groupby("strahler_order").sum()
print((100 * by_order / by_order.sum()).round(1))
