"""Summarize fixed dates for channel-only transport capacity sensitivities."""

import sys
from pathlib import Path

import pandas as pd

from data import daily, groups, unmatched

study = Path(sys.argv[1])
ref = daily(study, "black", "a0_k1")
common = ref.loc["1990":"1992-09-29"]
flags = dict(
    full=ref.index.year > 0,
    later=ref.period.eq("test"),
    **{
        k: v for k, v in groups(ref, "test").items() if k not in ["low", "high", "hits"]
    },
    tahoe=ref.index.isin(common.index) & ref.event.gt(0),
    tahoe_out=ref.index.isin(common.index) & ref.event.eq(0),
    spring=ref.index.to_series().between("1991-05-27", "1991-06-17"),
)
for k in common[common.event > 0].event.unique():
    flags["event" + str(k)] = ref.event.eq(k)
rows = []
for x in ["1", "0.1", "0.5", "2", "10"]:
    d = daily(Path.cwd(), "black", "y" + x)
    assert d[["peak", "volume", "hill"]].equals(ref[["peak", "volume", "hill"]])
    ea = d[flags["later"] & (d.event > 0)].groupby("event")[["sim", "obs_sed"]].sum()
    print(
        x,
        "hits",
        (ea.sim / ea.obs_sed).between(0.5, 1.5).sum(),
        "unmatched",
        len(unmatched(d)),
    )
    for k, f in flags.items():
        v = d[f]
        delta = v.sim - ref.loc[f, "sim"]
        idx = delta.abs().idxmax()
        rows.append(
            {
                "group": k,
                "sim_m3": v.volume.sum(),
                "obs_m3": v.obs_q.sum() * 86400 if k != "full" else None,
                "max_sim_daily_m3_s": v.volume.max() / 86400,
                "max_obs_daily_m3_s": v.obs_q.max() if k != "full" else None,
                "max_sim_peak_m3_s": v.peak.max(),
                "scale": x,
                "obs_kg": v.obs_sed.sum() if k != "full" else None,
                "hill_kg": v.hill.sum(),
                "det_kg": v.det.sum(),
                "dep_kg": v.dep.sum(),
                "export_kg": v.sim.sum(),
                "change_kg": delta.sum(),
                "max_day": idx.date(),
                "base_kg": ref.loc[idx, "sim"],
                "trial_kg": v.loc[idx, "sim"],
                "max_residual_kg": v.residual.abs().max(),
            }
        )
pd.DataFrame(rows).to_csv("capacity.csv", index=False, float_format="%.12g")
