"""Derive the day groups from archived observations and the admitted passes."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from route import HERE

work = Path(sys.argv[1])
dates = pd.date_range("1980-01-01", "1992-12-31", name="date")
prior = HERE.parent / "20261215_interval_channel"
obs = pd.read_csv(
    HERE.parent / "20261214_blackwood_hydrology/observed.csv",
    parse_dates=["date"],
    index_col="date",
)
d = pd.DataFrame(index=dates)
d["obs_kg"] = obs.sed
d["obs_m3"] = obs.q * 86400
h = pd.read_csv(work / "bw.csv")
assert len(h) == 58968 and (h.sediment > 0).sum() == 10056
h.index = pd.to_datetime(h.year.astype(str) + h.j.astype(str).str.zfill(3), format="%Y%j")
d["surface_m3"] = h.groupby(level=0).water.sum().reindex(dates, fill_value=0.0)
d["hills_kg"] = h.groupby(level=0).sediment.sum().reindex(dates, fill_value=0.0)
assert np.isclose(d.hills_kg.sum(), 15419357.835100621, rtol=1e-12)
windows = pd.read_csv(prior / "events.csv")
d["event"] = 0
for w in windows.itertuples():
    assert not d.loc[w.start : w.end, "event"].any()
    d.loc[w.start : w.end, "event"] = w.event
    np.testing.assert_allclose(d.loc[w.start : w.end, "obs_kg"].sum(), w.obs_kg, rtol=1e-11)
assert d.loc["1982":"1992-09-29"].notna().all().all()
d.to_csv(work / "inputs.csv", float_format="%.15g")
