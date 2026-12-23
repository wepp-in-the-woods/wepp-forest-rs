"""Validate the archived endpoint controls and build an offline comparison."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from network import here, old

pulse, out = map(Path, sys.argv[1:])
p = pd.read_csv(pulse / "pulses.csv")
assert len(p) == 980 and (p.stock_m3 >= 0).all()
assert np.isfinite(p.select_dtypes(include="number")).all().all()
assert not p.duplicated(["method", "case", "n", "crest", "rise_s", "step_s"]).any()
np.testing.assert_allclose(p.input_m3, p.crest * p.rise_s, rtol=2**-24)
# Count arithmetic for a full day of integrations and the longest (58-link) path.
assert (
    abs(p.residual_m3) <= np.finfo(float).eps * (86400 / p.step_s) * 58 * p.input_m3
).all()
a = pd.read_csv(old / "isolated/summary.csv")
z = p.query("method=='endpoint'").merge(
    a,
    left_on=["case", "crest", "rise_s", "n", "step_s"],
    right_on=["case", "peak_input", "rise_s", "n", "dt_s"],
    validate="1:1",
)
assert len(z) == len(a) == 420
for lhs, rhs in [
    ("lag_s", "centroid_s"),
    ("peak", "peak_out"),
    ("stock_m3_x", "stock_m3_y"),
    ("out_m3_x", "out_m3_y"),
]:
    np.testing.assert_array_equal(z[lhs], z[rhs])
p.drop(columns="us").to_csv(out / "pulses.csv", index=False, float_format="%.12g")
split = {}
for row in p[p.case.str.startswith("split")].itertuples():
    key = f"{round(row.n * 1000):03d}-{row.case[5:]}-{row.method}-{row.step_s}"
    split[key] = [row.lag_s, row.peak600]
base = (old.parent / "viewer.html").read_text().split("<main>")[0]
base = base.replace(
    "</head>",
    '<meta name="wepp-study" content="Rust 4587bff7 · Experimental MC4 routing · Fixed S8 inflows, five floods in 1997–2021">\n</head>',
)
body = (here / "viewer.html").read_text()
body = body.replace("/*DATA*/", (out / "display.json").read_text()).replace(
    "/*PULSE*/", json.dumps(split)
)
(out / "routing.html").write_text(
    base.replace("Streamflow calibration", "S9 channel routing") + body
)
