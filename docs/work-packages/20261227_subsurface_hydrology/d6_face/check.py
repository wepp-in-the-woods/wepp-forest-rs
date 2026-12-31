"""Check original controls, rejection examples, refinement and the field inventory."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
work = Path(sys.argv[1])


def table(name):
    df = pd.read_csv(work / (name + ".csv"))
    assert df.notna().all().all()
    assert np.isfinite(df.select_dtypes("number")).all().all()
    return df


sums = []
for name, n, key, fields, closure in [
    ("bounds", 72, "limited", ["overshoot", "undershoot", "rise"], "error"),
    ("stress", 2520, "method", ["overshoot", "inversion"], "closure"),
]:
    df = table(name)
    assert not df.failed.any() and len(df) == 3 * n
    for i, method in enumerate(["Exact", "Flux", "Balanced"]):
        subset = df[df[key] == i]
        assert len(subset) == n
        sums.append(
            (name, method, n, subset[fields].max().max(), subset[closure].abs().max())
        )
pd.DataFrame(
    sums, columns=["suite", "method", "cases", "largest_violation", "max_abs_closure"]
).to_csv(work / "uniform.csv", index=False, float_format="%.12g")

w = table("wave")
assert len(w) == 172
assert (w.query("test=='ramp'").diagnostic == 0).all()
assert (
    w.query(
        "test=='steady' and method=='Flux' and case in ['side_thread','cap','vary_area']"
    ).error
    == 0
).all()
assert (w.query("test=='steady' and method=='Balanced'").error == 0).all()
assert (
    w.query("test=='steady' and method=='Raw' and case=='side_thread'").error.item()
    > 0.15
)
assert (w.query("test=='wave' and method=='Flux'").diagnostic == 0).all()
assert (w.query("test=='wave' and method=='Raw'").diagnostic > 0).any()
for _, run in w.query(
    "method=='Flux' and steps==8 and test in ['leak','wave'] and case!='jump'"
).groupby("case"):
    assert len(run) == 4 and (run.sort_values("dx").error.diff().dropna() > 0).all()
dec = table("december")
assert len(dec) == 24
old = pd.read_csv(HERE.parent / "d5_integrated/matched.csv")
ref = old.query(
    "limited==0 and steps==8 and start=='1996-12-16' and mode==3 and n<=320"
)
for col in ["lateral", "returned", "end", "uptake", "basal"]:
    np.testing.assert_allclose(dec[dec.limited == 0][col], ref[col], rtol=1e-9, atol=0)
snapshot = table("snapshot")
assert (
    len(snapshot) == 71485
    and snapshot.same.sum() == 8748
    and (snapshot.source == 0).all()
)
high = snapshot[snapshot.kh > 4]
assert len(high) == 2527 and len(high.groupby(["basin", "hill"])) == 11
field = table("field")
keys = ["basin", "hill"]
assert len(field) == 1200
assert (
    field[["edge", "contact", "zero", "fast", "excluded", "eligible"]]
    .sum(axis=1)
    .groupby([field.method, field.steps])
    .sum()
    == len(snapshot)
).all()
for method, sub in field.groupby("method"):
    t = sub.pivot(index=keys, columns="steps", values="l1_vs_64_mm")
    assert t.shape == (75, 4) and (t[8] > t[16]).all() and (t[16] > t[32]).all()
    print(method, t.mean().to_dict())
assert field.query("steps==8 and method=='Exact'").eligible.sum() == 8053
new = field.query("steps==8 and method=='Flux'")
assert new.eligible.sum() == 70349 and new.fast.sum() == 8 and (new.changed > 0).all()
for name in ["profile", "refinement"]:
    r = table(name)
    assert len(r) == 750 and r.groupby(keys).size().eq(10).all()
    for key in ["vs_flux_mm", "vs_cascade_mm"]:
        t = r.query("steps==8").pivot(index=keys, columns="method", values=key)
        print(name, key, (t.Flux < t.Exact).sum(), t.mean().to_dict())
        print(t.groupby("basin").mean())
