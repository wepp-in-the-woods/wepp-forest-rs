"""Freeze observation support with no access to the candidate outputs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from stage import BLACK, CEDAR, HERE, PKG, load, sha

S8 = PKG / "20261222_s8_blackwood"
S12 = PKG / "20261223_blackwood_diagnosis/calibrated"
C, obs = [Path(arg).resolve() for arg in sys.argv[1:]]
s8 = load(S8 / "calibration/score.py")
g, loads, window, periods = s8.observations()
x = pd.read_csv(S12 / "daily.csv", parse_dates=["date"], index_col="date")
assert x.index.equals(g.index) and x.estimated.equals(g.estimated)
np.testing.assert_allclose(x.obs, g.mean_m3_s, rtol=1e-10)
c = pd.read_csv(CEDAR / "frost/daily.csv", parse_dates=["date"], index_col="date")
raw = pd.read_csv(C / "gauge.csv", parse_dates=["date"], index_col="date")
assert c.index.equals(pd.date_range("1980-01-01", "2003-12-31"))
assert c.Observed.dropna().index.equals(raw.index)
np.testing.assert_allclose(
    c.Observed.dropna(), raw.mean_cfs * 0.028316846592, rtol=1e-10
)
np.testing.assert_array_equal(c.estimated.loc[raw.index], raw.estimated)
stats = []
events = []


def mask(basin, label, idx, estimated, warning):
    frame = pd.DataFrame({"estimated": estimated, "warning": warning}, index=idx)
    for selection, ok in [
        ("all", frame.index.notna()),
        ("measured", ~frame.estimated),
        ("clean", ~frame.estimated & ~frame.warning),
    ]:
        ii = idx[ok]
        spans = []
        for part in np.split(
            ii, np.flatnonzero(np.diff(ii.to_numpy()) != np.timedelta64(1, "D")) + 1
        ):
            spans.append(str(part[0].date()) + ".." + str(part[-1].date()))
        stats.append(
            {
                "basin": basin,
                "period": label,
                "selection": selection,
                "eligible": len(ii),
                "excluded": len(idx) - len(ii),
                "dates": " ".join(spans),
            }
        )


mask("blackwood", "full", x.index, x.estimated, x.F_flag)
for label, a, b in [
    ("fit", "1982-01-01", "1994-12-31"),
    ("validation", "1995-01-01", "2003-09-29"),
]:
    days = c.loc[a:b].index
    mask("cedar", label, days, c.estimated.astype(bool), False)
    series = c.Observed.loc[days]
    picked = []
    for day in series.iloc[3:-3].sort_values(ascending=False, kind="stable").index:
        if all(abs((day - d).days) >= 7 for d in picked):
            picked.append(day)
            events.append(
                {
                    "basin": "cedar",
                    "pool": label,
                    "rank": len(picked),
                    "date": day.date(),
                    "obs": series[day],
                }
            )
            if len(picked) == 50:
                break
b_peaks = pd.read_csv(S12 / "events.csv")
for r in b_peaks.query("model=='F'").itertuples():
    assert np.isclose(x.obs[r.date], r.obs_m3_s)
    events.append(
        {
            "basin": "blackwood",
            "pool": r.pool,
            "rank": r.rank,
            "date": r.date,
            "obs": r.obs_m3_s,
        }
    )
assert len(events) == 250


def write(name, df):
    pd.DataFrame(df).to_csv(HERE / (name + ".csv"), index=False, float_format="%.12g")


write("masks", stats)
write("centers", events)
write("load_windows", periods)
sub = pd.read_csv(obs, parse_dates=["time"])
blocks = []
for center in ["1997-01-01", "2005-12-31", "2017-01-08", "2018-04-07", "2021-10-24"]:
    ix = pd.date_range(center, periods=193, freq="15min")
    q = sub[sub.event == center].set_index("time").q.loc[ix].to_numpy()
    assert np.isfinite(q).all() and len(q) == 193
    blocks.extend(
        {"event": center, "start": t, "observed": v}
        for t, v in zip(ix[:-1:2], (q[:-1:2] + 2 * q[1::2] + q[2::2]) / 4, strict=True)
    )
write("blocks", blocks)
grids = pd.read_csv(BLACK / "watershed/grids.csv")
write(
    "surveys",
    grids.query("group=='all'")[
        [
            "source",
            "start",
            "end",
            "close",
            "cells",
            "grid_mm",
            "grid_positive_pct",
            "grid_depth_m",
        ]
    ],
)
sources = [
    S8 / "daily.csv",
    S12 / "daily.csv",
    S12 / "events.csv",
    BLACK / "watershed/grids.csv",
    PKG / "20261214_blackwood_negative_sediment/windows.csv",
    CEDAR / "frost/daily.csv",
    C / "gauge.csv",
    obs,
]
write(
    "observations",
    [
        {
            "source": str(path.relative_to(PKG))
            if path.is_relative_to(PKG)
            else path.name,
            "sha256": sha(path),
        }
        for path in sources
    ],
)
