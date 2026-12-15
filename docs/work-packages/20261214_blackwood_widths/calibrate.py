"""Refit channel shear and compare the same dates and sources as the original geometry."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

parent = Path(__file__).resolve().parents[1]
sed = parent / "20261214_blackwood_sediment"
channel = parent / "20261214_blackwood_channel"
hydro = parent / "20261214_blackwood_hydrology"
sys.path.insert(0, str(hydro))
from score_flow import data, metrics, test, train

work, out = map(Path, sys.argv[1:])
out.mkdir(exist_ok=True)
prior = pd.read_csv(channel / "outlet.csv", index_col=0, parse_dates=[0])
d = prior[
    ["obs_q", "obs_kg", "event", "group", "rock25_hills_kg", "rock25_surface_m3"]
].copy()
windows = pd.read_csv(sed / "events.csv", parse_dates=["start", "end"]).query(
    "flow=='rock25' and pa==19"
)
assert windows.period.value_counts().to_dict() == {"fit": 19, "test": 17}
grid = (10, 15, 19, 25, 35, 50)
base = work / "rust/t19"
original = pd.DataFrame(
    {"q": prior.rust_m3 / 86400, "peak": prior.rust_peak}, index=d.index
)
new = {}
for pa in grid:
    path = work / f"rust/t{pa}"
    new[pa] = data(path, 13)
    for file in ("chan.out", "chanwb.out"):
        assert (base / "routed" / file).read_bytes() == (
            path / "routed" / file
        ).read_bytes()
    assert new[pa][["q", "peak"]].equals(data(base, 13)[["q", "peak"]])
    d[f"fixed_{pa}_kg"] = new[pa].sed

for label, sim in [("archived", original), ("fixed", new[19])]:
    d[label + "_q"] = sim.q
    d[label + "_peak"] = sim.peak
for pa in [10, 19]:
    d[f"archived_{pa}_kg"] = prior[f"t{pa}_kg"]
rows = []
events = []


def score(label, pa, period):
    mass = d[f"{label}_{pa}_kg"]
    q = d[label + "_q"]
    obs = d.obs_kg
    section = train if period == "fit" else test
    cases = []
    for w in windows[windows.period == period].itertuples():
        span = slice(w.start, w.end)
        assert d.event.loc[span].eq(w.event).all()
        total = mass.loc[span].sum()
        cases.append(
            {
                "widths": label,
                "pa": pa,
                "period": period,
                "event": w.event,
                "start": w.start.date(),
                "end": w.end.date(),
                "obs_q": d.obs_q.loc[span].mean(),
                "sim_q": q.loc[span].mean(),
                "obs_kg": w.obs_kg,
                "export_kg": total,
                "ratio": total / w.obs_kg,
                "hit": 0.5 * w.obs_kg <= total <= 1.5 * w.obs_kg,
            }
        )
    events.extend(cases)
    e = pd.DataFrame(cases)
    with np.errstate(divide="ignore"):
        loss = np.median(np.abs(np.log(e.ratio)))
    rows.append(
        {
            "widths": label,
            "pa": pa,
            "period": period,
            "hits": e.hit.sum(),
            "low": (e.ratio < 0.5).sum(),
            "high": (e.ratio > 1.5).sum(),
            "median_abs_log_ratio": loss,
            "event_kg": e.export_kg.sum(),
            "event_bias_pct": 100 * (e.export_kg.sum() / e.obs_kg.sum() - 1),
            "all_kg": mass.loc[section].sum(),
            "all_bias_pct": 100
            * (mass.loc[section].sum() / obs.loc[section].sum() - 1),
        }
    )
    return (-e.hit.sum(), loss, abs(pa - 19))


ranks = {pa: score("fixed", pa, "fit") for pa in grid}
winner = min(ranks, key=ranks.get)
print("Training winner", winner, flush=True)
for pa in [10, 19]:
    score("archived", pa, "fit")
    score("archived", pa, "test")
for pa in sorted({10, 19, winner}):
    score("fixed", pa, "test")
summary = pd.DataFrame(rows)
summary["selected"] = summary.widths.eq("fixed") & summary.pa.eq(winner)
flow = pd.DataFrame(
    [
        dict(
            widths=label,
            period=p,
            **metrics(d.loc[span, label + "_q"], d.loc[span, "obs_q"]),
        )
        for label in ["archived", "fixed"]
        for p, span in [("fit", train), ("test", test)]
    ]
)
groups = d.loc[test].groupby("group")
partition = groups[
    [
        "obs_kg",
        "rock25_hills_kg",
        "archived_19_kg",
        "fixed_19_kg",
        "archived_10_kg",
        "fixed_10_kg",
    ]
].sum()
partition["days"] = groups.size()
for file, table in [
    ("daily", d.reset_index()),
    ("scores", summary),
    ("flow", flow),
    ("events", pd.DataFrame(events)),
    ("partition", partition.reset_index()),
]:
    table.to_csv(out / f"{file}.csv", float_format="%.12g", index=False)
print(summary.round(4).to_string(index=False))
print(
    flow[["widths", "period", "kge", "nse", "bias_pct", "volume_m3"]]
    .round(6)
    .to_string(index=False)
)
