"""Compare the archived July 2020 outlet and current reference on shared dates."""

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from data import gauge, windows

old, new = map(Path, sys.argv[1:])
assert (
    hashlib.sha256((old / "ebe_pw0.txt").read_bytes()).hexdigest()
    == "6e1af93aa70c72ce77d0a2eb3e16161156cdaac1bf519b85be91fc3dcbb215e2"
)
e = np.loadtxt(old / "ebe_pw0.txt", skiprows=9, usecols=[0, 1, 2, 4, 6])
w = np.loadtxt(old / "chanwb.out", skiprows=11)
i = pd.date_range("1990-01-01", "2016-12-31")
np.testing.assert_array_equal(
    np.column_stack([i.day, i.month, i.year - 1989]), e[:, :3]
)
np.testing.assert_array_equal(
    np.column_stack([i.year, i.dayofyear, e[:, 3]]), w[:, [0, 1, 5]]
)
r = pd.read_csv(new / "routed/water_events.csv", float_precision="round_trip")
g = gauge("black")
np.testing.assert_array_equal(
    np.column_stack([g.index.year, g.index.dayofyear]), r[["year", "day"]]
)
assert r.element.eq(892).all()
g["jul20"] = pd.Series(e[:, 4], index=i)
g["rust"] = r.outlet_sediment_kg.values
g = g[g.period.notna()]
cut = g.obs_sed.quantile(0.95)
np.testing.assert_array_equal(windows(g.obs_sed, cut), g.event)
s = g.loc["1990":].copy()
cols = ["obs_sed", "jul20", "rust"]
assert len(s) == 1003 and np.isfinite(s[cols]).all().all()
rows = []
for col in cols:
    ids = windows(s[col], cut)
    for key, d in s.groupby(ids):
        if key:
            rows.append(
                dict(
                    series=col,
                    start=d.index[0].date(),
                    end=d.index[-1].date(),
                    observed_event=d.event.max(),
                    **{c + "_kg": d[c].sum() for c in cols},
                )
            )
print(pd.DataFrame(rows).to_csv(index=False, float_format="%.12g"), end="")
events = s[s.event > 0].groupby("event")[cols].sum()
ref = (
    pd.read_csv(Path(__file__).with_name("events.csv"))
    .query("site=='black' and case=='a0_k1'")
    .set_index("event")
    .loc[events.index]
)
np.testing.assert_allclose(
    events[["obs_sed", "rust"]], ref[["obs_kg", "sim_kg"]], rtol=1e-11
)
for c in cols:
    print(
        c,
        "hits",
        (events[c] / events.obs_sed).between(0.5, 1.5).sum(),
        "MAE kg",
        (events[c] - events.obs_sed).abs().mean(),
        "event kg",
        events[c].sum(),
        "outside kg",
        s.loc[s.event == 0, c].sum(),
        "all kg",
        s[c].sum(),
        "1992 kg",
        s.loc["1992":, c].sum(),
        file=sys.stderr,
    )
