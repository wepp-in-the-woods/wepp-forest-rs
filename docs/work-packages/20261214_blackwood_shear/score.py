"""Rank on early events only. Keep the downstream shear hypothesis separate."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

prior = Path(__file__).resolve().parents[1] / "20261214_blackwood_widths"
root = Path(sys.argv[1])
k = pd.read_csv(root / "coefficients.csv", index_col=0, float_precision="round_trip")
d = pd.read_csv(prior / "daily.csv", index_col=0, parse_dates=[0])
windows = pd.read_csv(prior / "events.csv", parse_dates=["start", "end"]).query(
    "widths=='fixed' and pa==19"
)
daily = d[["obs_kg", "event", "group"]].copy()
daily["no_surface_outside_events"] = (d.event == 0) & d.rock25_surface_m3.eq(0)
names = list(k.columns[3:])
for name in names:
    runs = root / name / "runs"
    for file, first, step, field in [("pw0.sol", 3, 3, 7), ("pw0.chn", 12, 10, 2)]:
        records = [
            line.split()
            for line in (runs / file).read_text().splitlines()[first::step]
            if line.strip()
        ]
        assert np.array_equal([float(record[field]) for record in records], k[name])
        assert all(float(record[field - 1]) == 1e-6 for record in records)
    a = pd.read_csv(root / name / "routed/water_events.csv")
    assert (
        np.isfinite(a.values).all() and (a >= 0).all().all() and a.element.eq(892).all()
    )
    assert np.array_equal(a.year, d.index.year) and np.array_equal(
        a.day, d.index.dayofyear
    )
    np.testing.assert_allclose(a.volume_m3 / 86400, d.fixed_q, rtol=1e-11, atol=0)
    assert np.array_equal(a.peak_m3_s, d.fixed_peak)
    daily[name] = a.outlet_sediment_kg.values
np.testing.assert_allclose(daily.uniform, d.fixed_19_kg, rtol=1e-11, atol=0)
scores = []
events = []
ranks = {}
for period in ("fit", "test"):
    section = (
        daily.loc["1982":"1985"] if period == "fit" else daily.loc["1986":"1992-09-29"]
    )
    quiet = (section.event == 0) & d.rock25_surface_m3.loc[section.index].eq(0)
    for name in names:
        records = []
        for w in windows[windows.period == period].itertuples():
            block = section.loc[w.start : w.end]
            assert block.event.eq(w.event).all()
            obs = block.obs_kg.sum()
            value = block[name].sum()
            records.append(
                {
                    "trial": name,
                    "period": period,
                    "event": w.event,
                    "start": w.start.date(),
                    "end": w.end.date(),
                    "obs_kg": obs,
                    "export_kg": value,
                    "ratio": value / obs,
                    "hit": abs(value - obs) <= obs / 2,
                }
            )
        events.extend(records)
        ev = pd.DataFrame(records)
        hits = ev.hit.sum()
        loss = np.median(abs(np.log(ev.ratio)))
        if period == "fit":
            ranks[name] = (-hits, loss)
        delta = daily[name] - daily.uniform
        date = delta.abs().idxmax()
        scores.append(
            {
                "trial": name,
                "period": period,
                "hits": hits,
                "min_pa": k[name].min(),
                "max_pa": k[name].max(),
                "mean_pa": np.average(k[name], weights=k.length_m),
                "obs_largest_two_kg": ev.nlargest(2, "obs_kg").obs_kg.sum(),
                "other_events_kg": ev.nsmallest(len(ev) - 2, "obs_kg").export_kg.sum(),
                "low": (ev.ratio < 0.5).sum(),
                "high": (ev.ratio > 1.5).sum(),
                "median_abs_log": loss,
                "event_kg": ev.export_kg.sum(),
                "obs_event_kg": ev.obs_kg.sum(),
                "event_bias_pct": 100 * (ev.export_kg.sum() / ev.obs_kg.sum() - 1),
                "quiet_kg": section.loc[quiet, name].sum(),
                "obs_quiet_kg": section.loc[quiet, "obs_kg"].sum(),
                "largest_two_kg": ev.nlargest(2, "obs_kg").export_kg.sum(),
                "all_kg": section[name].sum(),
                "obs_all_kg": section.obs_kg.sum(),
                "all_bias_pct": 100 * (section[name].sum() / section.obs_kg.sum() - 1),
                "history_kg": daily[name].sum(),
                "max_date": date.date(),
                "before_kg": daily.uniform[date],
                "after_kg": daily[name][date],
                "delta_kg": delta[date],
            }
        )
    if period == "fit":
        winner = min(names, key=ranks.get)
        print("Training winner", winner)
scores = pd.DataFrame(scores)
scores["selected"] = scores.trial.eq(winner)
# Compare against both the original uniform deck and a uniform deck at matched mean.
comparisons = []
for period in ("fit", "test"):
    table = scores[scores.period == period].set_index("trial")
    for name, row in table.iterrows():
        if name == "uniform" or name.startswith("control_"):
            continue
        controls = ["uniform"]
        if name.endswith("_anchored"):
            controls.append("control_" + name.split("_")[0])
        for control in controls:
            ref = table.loc[control]
            comparisons.append(
                {
                    "period": period,
                    "trial": name,
                    "control": control,
                    "quiet_change_pct": 100 * (row.quiet_kg / ref.quiet_kg - 1),
                    "floods_change_pct": 100
                    * (row.largest_two_kg / ref.largest_two_kg - 1),
                    "hits_change": row.hits - ref.hits,
                    "meets_goal": bool(
                        abs(row.quiet_kg - row.obs_quiet_kg)
                        < abs(ref.quiet_kg - ref.obs_quiet_kg)
                        and row.largest_two_kg >= ref.largest_two_kg
                        and row.hits >= ref.hits
                    ),
                }
            )
for file, table in [
    ("contrasts", pd.DataFrame(comparisons)),
    ("scores", scores),
    ("events", pd.DataFrame(events)),
    ("daily", daily.reset_index()),
]:
    table.to_csv(root / (file + ".csv"), float_format="%.12g", index=False)
print(
    scores[
        [
            "trial",
            "period",
            "hits",
            "low",
            "high",
            "median_abs_log",
            "event_bias_pct",
            "quiet_kg",
            "largest_two_kg",
            "all_bias_pct",
        ]
    ]
    .round(3)
    .to_string(index=False)
)
