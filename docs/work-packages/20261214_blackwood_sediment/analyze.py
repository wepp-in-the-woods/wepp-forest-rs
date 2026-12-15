"""Freeze shear choices using early events and evaluate predeclared comparisons."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from route import flows, here, shears

hydro = here.parent / "20261214_blackwood_hydrology"
prior = here.parent / "20261214_blackwood_negative_sediment"
sys.path.insert(0, str(hydro))
from score_flow import data, inputs, test, train

base, work, out = map(Path, sys.argv[1:])
out.mkdir(exist_ok=True)
obs = inputs()
supply = pd.read_csv(work / "boundary.csv", parse_dates=["date"], index_col="date")
assert supply.index.equals(obs.index)
window = pd.read_csv(prior / "windows.csv", parse_dates=["start", "end"])
window = window[window.site == 10336660]
assert window.period.value_counts().to_dict() == {"fit": 19, "test": 17}
routes = {}
history = pd.read_csv(hydro / "daily.csv", index_col="date", parse_dates=["date"])
totals = []
for name in ("control", "k75", *flows):
    src = base / name
    ref = data(src, 13)
    routes[name, 19] = ref
    for key in ["sed", "q", "peak"]:
        np.testing.assert_allclose(
            ref[key], history[name + "_" + key], rtol=1e-11, atol=0
        )
    for tau in shears if name in flows else ([10, 19] if name == "k75" else [19]):
        dst = src if tau == 19 else work / f"{name}_{tau}"
        sim = data(dst, 13)
        assert sim[["q", "peak"]].equals(ref[["q", "peak"]])
        for file in ("chan.out", "chanwb.out"):
            assert (src / "routed" / file).read_bytes() == (
                dst / "routed" / file
            ).read_bytes()
        routes[name, tau] = sim
        change = sim.sed - ref.sed
        day = change.abs().idxmax()
        totals.append(
            {
                "flow": name,
                "pa": tau,
                "days": len(sim),
                "volume_m3": sim.q.sum() * 86400,
                "hills_kg": supply[name].sum(),
                "export_kg": sim.sed.sum(),
                "baseline_kg": ref.sed.sum(),
                "largest_date": day.date() if tau != 19 else "",
                "largest_delta_kg": change[day],
                "before_kg": ref.sed[day] if tau != 19 else "",
                "after_kg": sim.sed[day] if tau != 19 else "",
            }
        )


def evaluate(name, tau, period):
    sim = routes[name, tau]
    events = []
    for w in window[window.period == period].itertuples():
        d = slice(w.start, w.end)
        assert np.isclose(obs.sed.loc[d].sum(), w.observed_kg, rtol=1e-9)
        kg = sim.sed.loc[d].sum()
        hills = supply[name].loc[d].sum()
        ratio = kg / w.observed_kg
        events.append(
            {
                "flow": name,
                "pa": tau,
                "period": period,
                "event": w.event,
                "start": w.start.date(),
                "end": w.end.date(),
                "obs_q": obs.q.loc[d].mean(),
                "sim_q": sim.q.loc[d].mean(),
                "obs_kg": w.observed_kg,
                "hills_kg": hills,
                "net_channel_kg": kg - hills,
                "export_kg": kg,
                "ratio": ratio,
                "hit": 0.5 <= ratio <= 1.5,
            }
        )
    ev = pd.DataFrame(events)
    d = train if period == "fit" else test
    with np.errstate(divide="ignore"):
        loss = np.abs(np.log(ev.ratio))
    row = {
        "flow": name,
        "pa": tau,
        "period": period,
        "events": len(ev),
        "hits": ev.hit.sum(),
        "low": (ev.ratio < 0.5).sum(),
        "high": (ev.ratio > 1.5).sum(),
        "median_abs_log_ratio": np.median(loss),
        "observed_kg": ev.obs_kg.sum(),
        "hills_kg": ev.hills_kg.sum(),
        "export_kg": ev.export_kg.sum(),
        "event_bias_pct": 100 * (ev.export_kg.sum() / ev.obs_kg.sum() - 1),
        "mae_kg": (ev.export_kg - ev.obs_kg).abs().mean(),
        "all_obs_kg": obs.sed.loc[d].sum(),
        "all_export_kg": sim.sed.loc[d].sum(),
        "all_bias_pct": 100 * (sim.sed.loc[d].sum() / obs.sed.loc[d].sum() - 1),
    }
    return row, events


scores, events = [], []
rank = {}
for (name, tau), sim in routes.items():
    row, part = evaluate(name, tau, "fit")
    scores.append(row)
    events.extend(part)
    rank[name, tau] = (-row["hits"], row["median_abs_log_ratio"], abs(tau - 19))
selected = {name: min(shears, key=lambda tau: rank[name, tau]) for name in flows}
print("Selected from training", selected)
daily = obs.rename(columns={"q": "obs_q", "sed": "obs_kg"})[["obs_q", "obs_kg"]].copy()
for (name, tau), sim in routes.items():
    if name in flows and tau not in {selected[name], 10, 19}:
        continue
    row, part = evaluate(name, tau, "test")
    scores.append(row)
    events.extend(part)
    daily[name + "_q"] = sim.q
    daily[name + "_hills_kg"] = supply[name]
    daily[name + "_surface_m3"] = supply[name + "_surface_m3"]
    daily[f"{name}_{tau}_kg"] = sim.sed
scores = pd.DataFrame(scores)
scores["selected"] = [r.pa == selected.get(r.flow) for r in scores.itertuples()]
events = pd.DataFrame(events)
previous = pd.read_csv(prior / "events.csv")
previous = previous[(previous.site == 10336660) & (previous.trial == "tau10")]
audit = events[(events.flow == "k75") & (events.pa == 10) & (events.period == "test")]
assert np.array_equal(audit.event, previous.event) and np.array_equal(
    audit.hit, previous.hit
)
assert np.allclose(audit.export_kg, previous.predicted_kg, rtol=1e-10, atol=0)
print(
    scores[
        [
            "flow",
            "pa",
            "period",
            "selected",
            "hits",
            "low",
            "high",
            "median_abs_log_ratio",
            "event_bias_pct",
            "all_bias_pct",
        ]
    ]
    .round(3)
    .to_string(index=False)
)
for file, table in [
    ("scores", scores),
    ("events", events),
    ("daily", daily.reset_index()),
    ("totals", pd.DataFrame(totals)),
]:
    table.to_csv(out / (file + ".csv"), index=False, float_format="%.12g")
