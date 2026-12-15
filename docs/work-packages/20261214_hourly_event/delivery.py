"""Check time and mass consistency in the production hillslope tables."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
folder = root / "interchange"


def read(name):
    return pd.read_parquet(folder / f"H.{name}.parquet")


ebe = read("ebe")
elem = read("element")
events = read("pass").query('event=="EVENT"')
keys = ["wepp_id", "year", "julian"]
totals = []
for i, width in enumerate([43.1052293811319, 78.0, 107.5, 102.4], 1):
    e = ebe[ebe.wepp_id == i]
    g = elem[elem.wepp_id == i]
    p = events[events.wepp_id == i].merge(e, on=keys, validate="one_to_one")
    assert len(p) == (events.wepp_id == i).sum()
    spatial = (
        e["Av-det"] * e["Det-Len"] + e["Av-dep"] * e["Dep-Len"] - e["Sed.Del"]
    ).abs()
    timing = (g.Runoff - g.PeakRO * g.EffDur).abs()
    mass = p.filter(like="sedcon").sum(axis=1) * p.runvol
    toe = p["Sed.Del"] * width
    fractions = p[["clot", "slot", "saot", "laot", "sdot"]]
    assert (fractions >= 0).all().all() and (mass >= 0).all()
    frac_error = (fractions.sum(axis=1) - (mass > 0).astype(int)).abs()
    budget = (p.tdet - p.tdep - mass).abs()
    net = (toe - mass).abs()
    eps = np.finfo(float).eps
    # At most 24 hourly solves, 100 reaches per plane, five classes.
    assert (frac_error <= 32 * eps).all()
    assert (net <= 32 * eps * toe).all()
    assert (
        spatial <= 256 * eps * (e["Av-det"] * e["Det-Len"] - e["Av-dep"] * e["Dep-Len"])
    ).all()
    assert (budget <= 256 * eps * (p.tdet + p.tdep)).all()
    assert (timing <= 32 * np.finfo("f").eps * g.Runoff).all()
    totals.append(
        {
            "id": i,
            "ebe": len(e),
            "passes": len(p),
            "delivered_kg": (e["Sed.Del"] * width).sum(),
            "admitted_kg": mass.sum(),
            "max_fraction": frac_error.max(),
            "max_timing_mm": timing.max(),
            "max_ebe_kg_m": spatial.max(),
            "max_gross_kg": budget.max(),
            "max_toe_kg": net.max(),
        }
    )
df = pd.DataFrame(totals)
print(df.to_string(index=False))
df.to_csv(root / "delivery.csv", index=False, float_format="%.12g")
