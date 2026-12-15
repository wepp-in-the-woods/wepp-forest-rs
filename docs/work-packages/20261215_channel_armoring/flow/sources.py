"""Summarize water-normalized capacity and source-specific threshold crossings."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
dst = Path(sys.argv[1])
e = pd.read_csv(here / "events.csv")
d = pd.read_csv(here / "window_days.csv")
g = pd.read_csv(here.parents[1] / "20261214_sediment_calibration/10336660.csv")
cut = g.loc[g.period.notna(), "obs_sed"].quantile(0.95)
rows = []
for r in e.itertuples():
    if r.group == "matched":
        continue
    col = "event" if r.group == "observed" else "modeled"
    t = d[d[col] == int(r.id[1:])]
    assert len(t) == r.days
    np.testing.assert_allclose(t.cap.sum() / 1000, r.capacity_t, rtol=1e-10)
    np.testing.assert_allclose(t.sim.sum() / 1000, r.export_t, rtol=1e-10)
    # Topsoil 7% clay. Specific gravities from erosion_operands.rs.
    vol = sum(
        t[f"cap{i}"].sum() / (1000 * sg)
        for i, sg in enumerate([2.6, 2.65, 1.8, 1.6, 2.65], 1)
    )
    rows.append(
        {
            "id": r.id,
            "group": r.group,
            "period": r.period,
            "start": r.start,
            "end": r.end,
            "dominant": "hillslope" if r.hills_t > r.det_t else "channel",
            "hill_t": r.hills_t,
            "channel_t": r.det_t,
            "export_t": r.export_t,
            "measured_t": r.measured_t,
            "hill_max_t_day": t.hill.max() / 1000,
            "channel_max_t_day": t.det.max() / 1000,
            "hill_days_ge_threshold": (t.hill >= cut).sum(),
            "channel_days_ge_threshold": (t.det >= cut).sum(),
            "volume_m3": r.volume_m3,
            "capacity_kg_m3": t.cap.sum() / t.volume.sum(),
            "particle_m3_per_100_m3_water": vol * 100 / t.volume.sum(),
            "sim_mg_L": 1000 * t.sim.sum() / t.volume.sum(),
            "channel_mg_L": 1000 * t.det.sum() / t.volume.sum(),
            "gauge_mg_L": 1000 * t.obs_sed.sum() / t.observed_m3.sum(),
        }
    )
s = pd.DataFrame(rows)
s.to_csv(dst / "sources.csv", index=False, float_format="%.12g")
obs = d[(d.period == "test") & (d.event > 0)]
pairs = []
for r in s.query(
    "period=='test' and group=='unmatched' and dominant=='channel'"
).itertuples():
    for v in d[d.modeled == int(r.id[1:])].itertuples():
        distance = np.hypot(np.log(obs.mean_q / v.mean_q), np.log(obs.peak / v.peak))
        ref = obs.loc[distance.idxmin()]
        pairs.append(
            {
                "id": r.id,
                "day": v.date,
                "reference": ref.date,
                "log_distance": distance.min(),
                **{
                    prefix + k: getattr(row, k)
                    for row, prefix in [(v, ""), (ref, "ref_")]
                    for k in [
                        "mean_q",
                        "peak",
                        "volume",
                        "det",
                        "obs_sed",
                        "observed_m3",
                    ]
                },
            }
        )
pd.DataFrame(pairs).to_csv(dst / "pairs.csv", index=False, float_format="%.12g")
print(
    s.query("group=='unmatched'")
    .groupby(["period", "dominant"])[["hill_t", "channel_t", "export_t", "measured_t"]]
    .sum()
)
