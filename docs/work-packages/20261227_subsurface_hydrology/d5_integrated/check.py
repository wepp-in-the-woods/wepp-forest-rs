"""Summarize the small benchmarks only after checking gate conditions."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

w = Path(sys.argv[1])
old = Path(__file__).resolve().parents[1] / "d5_spatial"


def fetch(stem):
    return pd.read_csv(w / (stem + ".csv"))


def write(data, name):
    data.to_csv(w / (name + ".csv"), index=False, float_format="%.10g")


r = fetch("bounds")
assert r.groupby("limited").size().to_list() == [72] * 4
assert r.groupby("limited").failed.sum().to_list() == [0, 27, 24, 0]
p = fetch("stress")
assert p.groupby("method").size().to_list() == [2520] * 3
assert p.groupby("method").failed.sum().to_list() == [0, 12, 0]
p["closure"] = abs(p.closure)
write(
    p.groupby(["method", "steps", "kv", "vmax"], as_index=False).agg(
        cases=("failed", "size"),
        failed=("failed", "sum"),
        overshoot=("overshoot", "max"),
        inversion=("inversion", "max"),
        closure=("closure", "max"),
    ),
    "competition",
)
write(p.loc[p.failed], "failures")
write(r[r.limited == 3], "activation")
ref = fetch("reference")
assert (ref.error.diff().dropna() < 0).all()
assert (ref.increment.diff().dropna() < 0).all()
probe = fetch("probe")
assert len(probe) == 264
assert (probe.steps * probe.dx >= 2).all()
pulse = probe.query("case=='pulse'").copy()
scale = 320 * pulse.steps + 80 / pulse.dx
assert (abs(pulse.early + pulse.stored - 1) < scale * np.finfo(float).eps).all()
assert (abs(pulse.total - 1) < scale * np.finfo(float).eps).all()
for name in ("constant", "smooth", "shock", "pulse"):
    q = probe[probe.case == name]
    for _, a in q[q.steps == 120].groupby("limited"):
        if name in ("smooth", "shock"):
            assert (a.L1.diff().dropna() < 0).all()
        if name == "constant":
            assert a.L1.max() == 0.0
        if name == "pulse":
            assert (a.variance.diff().dropna() < 0).all()
write(probe, "transport")
# The earlier experiment used the same control and independent solution.
for name, frame in [("reference", ref), ("probe", probe[probe.limited == 0])]:
    check = pd.read_csv(old / (name + ".csv"))
    if name == "probe":
        check = check[check.limited == 0]
    keys = [k for k in frame if k != "seconds"]
    pd.testing.assert_frame_equal(check[keys], frame[keys], rtol=5e-10, atol=0)

# Exact convolution for a linear chain with prescribed deficit payment.
pair = fetch("pair")
a = 1 - 0.5 / 8
donor = 4 * (-np.expm1(-2 * a))
receiver = 2 * (1 - (1 + 2 * a) * np.exp(-2 * a))
toe = ((8 * a - donor) / 2 - receiver) / 2
for name, answer in [("donor", donor), ("receiver", receiver), ("toe", toe)]:
    pair[name + "_error"] = pair[name] - answer
assert (abs(pair.donor_error) < 8 * (pair.steps + 4) * np.finfo(float).eps).all()
assert (pair.receiver_error.abs().diff().dropna() < 0).all()
write(pair, "lag")
