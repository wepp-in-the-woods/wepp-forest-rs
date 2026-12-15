"""Score Blackwood loads against outlet capacity and audit interior constraints."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from data import daily, windows

study, work, cap = map(Path, sys.argv[1:])
d = daily(study, "black", "a0_k1")
a = np.memmap(work / "audit.bin", mode="r", dtype="<f8").reshape(len(d), 306, 31)
assert np.isfinite(a).all()
np.testing.assert_array_equal(
    a[:, :, 0], np.broadcast_to(np.arange(len(d))[:, None], a.shape[:2])
)
np.testing.assert_array_equal(
    a[:, :, 1], np.broadcast_to(np.arange(587, 893), a.shape[:2])
)
o = a[:, -1]
np.testing.assert_array_equal(o[:, 2], d.volume)
np.testing.assert_array_equal(o[:, 4], d.sim)
for k, col in [(5, "det"), (6, "dep")]:
    np.testing.assert_allclose(a[:, :, k].sum(axis=1), d[col], rtol=1e-12, atol=1e-12)
np.testing.assert_allclose(o[:, 26:].sum(axis=1), d.sim, rtol=2e-15, atol=0)
assert (a[:, :, 21:] >= 0).all()
d["cap"] = o[:, 21:26].sum(axis=1)
d["out_limit"] = o[:, 19]
d["out_class"] = o[:, 20]
for k in range(5):
    d["cap" + str(k + 1)] = o[:, 21 + k]
    np.testing.assert_array_equal(o[:, 26 + k], d["c" + str(k + 1)])
for j, name in enumerate(
    [
        "inlets",
        "blocked_inlets",
        "attenuated_inlets",
        "segments",
        "case3",
        "enddet",
        "limited",
        "limited_kg",
        "saturated",
        "class_at_cap",
        "class_at_cap_kg",
        "eroding",
    ]
):
    d[name] = a[:, :, 7 + j].sum(axis=1)
d["constrained"] = d.enddet + d.limited
base = pd.read_csv(work / "out/water_events.csv", float_precision="round_trip")
for x in ["0.1", "10"]:
    r = pd.read_csv(cap / f"black_y{x}/water_events.csv", float_precision="round_trip")
    np.testing.assert_array_equal(r.volume_m3, base.volume_m3)
    np.testing.assert_array_equal(r.peak_m3_s, d.peak)
    d["x" + x] = r.outlet_sediment_kg.values
d = d[d.period.notna()].copy()
cut = d.obs_sed.quantile(0.95)
np.testing.assert_array_equal(windows(d.obs_sed, cut), d.event)
d["modeled"] = windows(d.sim, cut)
d["mean_q"] = d.volume / 86400
d["observed_m3"] = d.obs_q * 86400
d["util_pct"] = 100 * d.sim / d.cap


def save(df, name):
    df.to_csv(work / (name + ".csv"), index=False, float_format="%.12g")


save(d.reset_index(), "daily")
save(d[(d.event > 0) | (d.modeled > 0)].reset_index(), "window_days")
rows = []
for column in ["event", "modeled"]:
    for i, t in d.groupby(column):
        if not i:
            continue
        assert t.period.nunique() == 1
        group = (
            "observed"
            if column == "event"
            else ("matched" if t.event.any() else "unmatched")
        )
        lab = ("O" if column == "event" else "S") + str(i)
        g = {
            "id": lab,
            "group": group,
            "period": t.period.iloc[0],
            "start": t.index[0].date(),
            "end": t.index[-1].date(),
            "days": len(t),
            "mean_m3_s": t.mean_q.mean(),
            "max_mean_m3_s": t.mean_q.max(),
            "peak_m3_s": t.peak.max(),
            "gauge_mean_m3_s": t.obs_q.mean(),
            "gauge_max_mean_m3_s": t.obs_q.max(),
            "volume_m3": t.volume.sum(),
            "gauge_m3": t.observed_m3.sum(),
            "peak_day": t.peak.idxmax().date(),
            "peak_day_mean_m3_s": t.mean_q.loc[t.peak.idxmax()],
            "peak_ratio": t.peak.max() / t.mean_q.loc[t.peak.idxmax()],
            "hill_share": t.hill.sum() / t.sim.sum(),
            "max_class_day_pct": 100
            * max((t[f"c{j}"] / t[f"cap{j}"]).max() for j in range(1, 6)),
            "sed_day": t.sim.idxmax().date(),
            "measured_t": t.obs_sed.sum() / 1000,
            "export_t": t.sim.sum() / 1000,
            "capacity_t": t.cap.sum() / 1000,
            "used_pct": 100 * t.sim.sum() / t.cap.sum(),
            "max_daily_pct": t.util_pct.max(),
            "gauge_pct": 100 * t.obs_sed.sum() / t.cap.sum(),
            "max_gauge_day_pct": (100 * t.obs_sed / t.cap).max(),
            "det_t": t.det.sum() / 1000,
            "dep_t": t.dep.sum() / 1000,
            "hills_t": t.hill.sum() / 1000,
            "at_limit_det_pct": 100 * t.limited_kg.sum() / t.det.sum(),
            "x01_t": t["x0.1"].sum() / 1000,
            "x10_t": t.x10.sum() / 1000,
        }
        for k in [
            "inlets",
            "blocked_inlets",
            "attenuated_inlets",
            "segments",
            "case3",
            "enddet",
            "limited",
            "constrained",
            "limited_kg",
            "saturated",
            "class_at_cap",
            "class_at_cap_kg",
            "eroding",
            "out_limit",
            "out_class",
        ]:
            g[k] = int(t[k].sum()) if not k.endswith("_kg") else t[k].sum()
        for j in range(1, 6):
            g[f"c{j}_t"] = t[f"c{j}"].sum() / 1000
            g[f"cap{j}_t"] = t[f"cap{j}"].sum() / 1000
        rows.append(g)
e = pd.DataFrame(rows)
save(e, "events")


def auc(a, b):
    diff = np.subtract.outer(np.array(a), np.array(b))
    return (np.sum(diff > 0) + 0.5 * np.sum(diff == 0)) / diff.size


stats = []
for p, m in [
    ("test", e.period == "test"),
    ("fit", e.period == "fit"),
    ("all", e.period.notna()),
]:
    q = e[m]
    b = q[q.group == "unmatched"]
    for group in ["observed", "matched"]:
        u = q[q.group == group]
        for col in [
            "mean_m3_s",
            "max_mean_m3_s",
            "peak_m3_s",
            "peak_ratio",
            "gauge_mean_m3_s",
            "gauge_max_mean_m3_s",
            "volume_m3",
            "gauge_m3",
            "days",
        ]:
            x, y = u[col], b[col]
            stats.append(
                {
                    "period": p,
                    "group": group,
                    "quantity": col,
                    "n": len(x),
                    "n_unmatched": len(y),
                    "median": x.median(),
                    "q25": x.quantile(0.25),
                    "q75": x.quantile(0.75),
                    "unmatched_median": y.median(),
                    "unmatched_q25": y.quantile(0.25),
                    "unmatched_q75": y.quantile(0.75),
                    "pair_fraction": auc(x, y),
                    "unmatched_inside": ((y >= x.min()) & (y <= x.max())).sum(),
                    "reference_inside": ((x >= y.min()) & (x <= y.max())).sum(),
                }
            )
save(pd.DataFrame(stats), "distribution")
print(
    e.groupby(["period", "group"])[
        [
            "segments",
            "constrained",
            "out_limit",
            "out_class",
            "limited_kg",
            "dep_t",
            "export_t",
            "capacity_t",
        ]
    ]
    .sum()
    .to_string()
)

# Remove padding and the bridge days below threshold. Keep one vote per window.
core = []
for row in e.itertuples():
    obs = row.group == "observed"
    t = d.loc[row.start : row.end]
    t = t[(t.obs_sed if obs else t.sim) >= cut]
    i = t.peak.idxmax()
    core.append(
        {
            "id": row.id,
            "period": row.period,
            "group": row.group,
            "days": len(t),
            "mean_m3_s": t.mean_q.mean(),
            "peak_m3_s": t.peak.max(),
            "peak_ratio": t.peak.max() / t.mean_q.loc[i],
            "gauge_mean_m3_s": t.obs_q.mean(),
        }
    )
core = pd.DataFrame(core)
save(core, "core")
for f in [e, core]:
    print(
        f[f.period == "test"]
        .groupby("group")[["mean_m3_s", "peak_m3_s", "peak_ratio", "gauge_mean_m3_s"]]
        .median()
        .to_string()
    )
