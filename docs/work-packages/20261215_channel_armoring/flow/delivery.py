"""Channel delivery of sediment entering from the hillslope passes only."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent))
from data import daily, unmatched

study, out = map(Path, sys.argv[1:])
b = daily(study, "black", "a0_k1")
d = daily(study, "black", "no_detach")
assert b[["hill", "volume", "peak", "local", "surface"]].equals(
    d[["hill", "volume", "peak", "local", "surface"]]
)
print(
    "det",
    d.det.sum(),
    "deposition",
    d.dep.sum(),
    "max residual",
    d.residual.abs().max(),
)
u = unmatched(b)
n = unmatched(d)
print("new", [(t[0].date(), t[-1].date()) for t in n])
ix = b.index
e = pd.read_csv(here / "events.csv", parse_dates=["start", "end"])
masks = {
    "all_1980_1992": ix.year > 0,
    "test": b.period == "test",
    "observed": (b.period == "test") & (b.event > 0),
    "outside": (b.period == "test") & (b.event == 0),
    "unmatched": ix.isin(np.concatenate(u)),
}
for group, f in [
    ("hill_majority", e.hills_t > e.det_t),
    ("channel_majority", e.hills_t <= e.det_t),
]:
    s = e[(e.group == "unmatched") & (e.period == "test") & f]
    masks[group] = ix.isin(
        np.concatenate([pd.date_range(v.start, v.end) for v in s.itertuples()])
    )
for r in e[e.group != "matched"].itertuples():
    masks[r.id] = (ix >= r.start) & (ix <= r.end)
rows = []
for k, f in masks.items():
    t = d[f]
    r = b[f]
    h = t.hill.sum()
    rows.append(
        {
            "window": k,
            "days": len(t),
            "hill_kg": h,
            "standard_det_kg": r.det.sum(),
            "standard_dep_kg": r.dep.sum(),
            "standard_export_kg": r.sim.sum(),
            "zero_k_det_kg": t.det.sum(),
            "zero_k_dep_kg": t.dep.sum(),
            "zero_k_export_kg": t.sim.sum(),
            **{f"zero_k_c{i}_kg": t[f"c{i}"].sum() for i in range(1, 6)},
            "zero_k_transfer_kg": t.handoff.sum(),
            "zero_k_residual_kg": t.residual.sum(),
            "delivery_pct": 100 * t.sim.sum() / h if h else None,
            "zero_k_max_kg_day": t.sim.max(),
            "zero_k_unmatched_overlap": sum(t.index.isin(j).any() for j in n),
        }
    )
z = pd.DataFrame(rows)
print(z.iloc[:7].to_string(index=False))
print(
    z.iloc[-8:][
        [
            "window",
            "hill_kg",
            "zero_k_dep_kg",
            "zero_k_export_kg",
            "delivery_pct",
            "zero_k_unmatched_overlap",
        ]
    ].to_string(index=False)
)
z.to_csv(out / "delivery.csv", index=False, float_format="%.14g")
cut = d.loc[d.period.notna(), "obs_sed"].quantile(0.95)
for src in (b, d):
    test = src[src.period == "test"]
    print(
        "Threshold days, outside observed dates",
        (test.sim >= cut).sum(),
        ((test.event == 0) & (test.sim >= cut)).sum(),
    )
