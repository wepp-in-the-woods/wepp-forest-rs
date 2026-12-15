"""Verify archived summaries using the daily series and focal reach records."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
r = pd.read_csv(root / "reaches.csv")
s = pd.read_csv(root / "scores.csv", index_col="trial")
d = pd.read_csv(root / "outlet.csv", index_col="date")
v = d[d.group != "unscored"]
quiet = v.group == "no_runoff"
for trial, row in s.iterrows():
    col = trial + "_kg"
    by_event = v[v.event != 0].groupby("event").sum(numeric_only=True)
    assert (
        (by_event[col] - by_event.obs_kg).abs() <= by_event.obs_kg / 2
    ).sum() == row.within
    np.testing.assert_allclose(
        [
            v.loc[quiet, col].sum(),
            by_event[col].sum(),
            v[col].sum(),
            d.loc["1987-05-01", col],
        ],
        [row.no_runoff_kg, row.events_kg, row.validation_kg, row.may1_kg],
        rtol=2e-11,
        atol=0,
    )
for pa in (19, 10):
    b = pd.read_csv(root / f"budget{pa}.csv", index_col="date")
    q = b.loc[v[quiet].index]
    m = r[r.pa == pa].set_index("element")
    assert len(m) == 306 and m.index.is_unique
    assert (m.detached_kg > 0).equals(m.above_critical)
    assert (m.deposited_kg == 0).all() and (m.hills_kg == 0).all()
    for e in m.itertuples():
        ids = [p for p in (e.parent1, e.parent2, e.parent3) if p]
        np.testing.assert_allclose(
            m.loc[ids, "sent_kg"].sum(), e.inlet_kg, rtol=2e-11, atol=0
        )
    day = b.loc["1987-05-01"]
    for field in [
        "detached_kg",
        "deposited_kg",
        "lateral_m3",
        "base_m3",
        "delta_m3",
        "loss_m3",
    ]:
        np.testing.assert_allclose(m[field].sum(), day[field], rtol=2e-11, atol=0)
    np.testing.assert_allclose(b.outlet_kg, d[f"t{pa}_kg"], rtol=2e-11, atol=0)
    assert (q.hills_kg == 0).all()
    print(pa, "Pa, no surface runoff outside events")
    print(
        q[["detached_kg", "deposited_kg", "outlet_kg", "residual_kg", "handoff_kg"]]
        .sum()
        .round(6)
        .to_dict()
    )
    print(
        "Days detaching, depositing, above critical count equals detaching count, median reaches detaching, max abs residual kg"
    )
    print(
        (q.detaching > 0).sum(),
        (q.depositing > 0).sum(),
        (q.detaching == q.above_critical).sum(),
        q.detaching.median(),
        q.residual_kg.abs().max(),
    )
    print(
        "Full period, largest residual",
        b.residual_kg.abs().idxmax(),
        b.residual_kg.abs().max(),
    )
    print(
        "Top 10 share",
        m.detached_kg.nlargest(10).sum() / day.detached_kg,
        "water residual m3",
        day.lateral_m3
        + day.base_m3
        + day.surface_m3
        + day.local_m3
        - day.loss_m3
        - day.delta_m3
        - day.outlet_m3,
    )
    strict = q[
        (q.local_m3 == 0)
        & (d.loc[q.index, "rust_m3"] <= 86400 * d.loc[q.index, "obs_q"])
    ]
    print(
        "No local runoff and Q ≤ observed",
        len(strict),
        strict.outlet_kg.sum(),
        d.loc[strict.index, "obs_kg"].sum(),
    )
    print(
        "Flood sources (kg)",
        b.loc[v[v.group == "floods"].index, ["hills_kg", "detached_kg", "deposited_kg"]]
        .sum()
        .to_dict(),
    )
    assert (q.detaching > 0).all()
    reference = d.loc[v.index, "forest_t" + str(pa) + "_kg"]
    native = reference[v.event > 0].groupby(v.event).sum()
    simulated = v.loc[v.event > 0, f"t{pa}_kg"].groupby(v.event).sum()
    measured = v.loc[v.event > 0, "obs_kg"].groupby(v.event).sum()
    assert (
        (native / measured)
        .between(0.5, 1.5)
        .equals((simulated / measured).between(0.5, 1.5))
    )
