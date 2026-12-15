"""Recalculate window statistics from the saved daily comparison."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])


def read(name):
    return pd.read_csv(root / f"{name}.csv")


d = read("daily").set_index("date")
pairs = read("pairs").set_index("date")
assert pairs.index.equals(d.index) and len(d) == 4749
assert (d.group == "no_runoff").sum() == 1729
events = read("events")
scores = read("scores")
train = scores.query("widths=='fixed' and period=='fit'")
assert len(train) == 6
chosen = min(
    train.itertuples(), key=lambda r: (-r.hits, r.median_abs_log_ratio, abs(r.pa - 19))
)
assert chosen.selected and chosen.pa == 10
for r in scores.itertuples():
    e = events[
        (events.pa == r.pa) & (events.widths == r.widths) & (events.period == r.period)
    ]
    mass = d[f"{r.widths}_{r.pa}_kg"]
    assert len(e) == (19 if r.period == "fit" else 17)
    for w in e.itertuples():
        part = d.loc[w.start : w.end]
        assert part.event.eq(w.event).all() and (d.event == w.event).sum() == len(part)
        np.testing.assert_allclose(
            [part.obs_kg.sum(), mass.loc[w.start : w.end].sum()],
            [w.obs_kg, w.export_kg],
            rtol=2e-11,
            atol=0,
        )
        assert (abs(w.export_kg - w.obs_kg) <= w.obs_kg / 2) == w.hit
        if r.period == "test" and r.widths == "fixed":
            native = pairs.loc[w.start : w.end, f"forest_{r.pa}_kg"].sum()
            assert (abs(native - w.obs_kg) <= w.obs_kg / 2) == w.hit
    assert e.hit.sum() == r.hits
    np.testing.assert_allclose(
        np.median(abs(np.log(e.export_kg / e.obs_kg))),
        r.median_abs_log_ratio,
        rtol=2e-11,
    )
for pa in (19, 10):
    test = events[(events.period == "test") & (events.pa == pa)]
    assert test.groupby("event").hit.nunique().eq(1).all()
    direct = pairs[f"direct_{pa}_kg"]
    np.testing.assert_allclose(
        pairs[f"held_{pa}_kg"] + direct, d[f"fixed_{pa}_kg"], rtol=2e-11, atol=0
    )
    print(
        pa,
        "Pa, direct changes",
        direct.ne(0).sum(),
        direct[d.group != "unscored"].ne(0).sum(),
        "validation",
        direct[d.group == "no_runoff"].ne(0).sum(),
        "without runoff",
    )
    b = read(f"budget{pa}").set_index("date")
    assert b.index.equals(d.index)
    print(
        "Detachment on days without runoff",
        b.loc[d.group == "no_runoff", "detaching"].describe().to_dict(),
    )
    print("Max absolute sediment residual, kg", b.residual_kg.abs().max())
print(
    "Verified training choice, 36 windows, native validation classifications and paired widths."
)
