"""Independent ledgers, paired comparison, archive checks. Lengths are metres unless indicated."""

import pandas as pd
import numpy as np
from pathlib import Path

o = Path("results")


def read(name):
    return pd.concat(
        [
            pd.read_csv(o / f"{name}_{m}.csv", float_precision="round_trip").assign(
                mode=m
            )
            for m in "SD"
        ],
        ignore_index=True,
    )


def save(q, name):
    q.to_csv(o / (name + ".csv"), index=False, float_format="%.13g")


def eps(x):
    return np.where(x["mode"].eq("S"), np.finfo("float32").eps, np.finfo("float64").eps)


s = read("summary")
assert len(s) == 504 and np.isfinite(s.select_dtypes("number")).all().all()
s["plot_m3"] = 13.5 * s.lateral
s["first5_pct"] = 100 * s.first5 / s.lateral.where(s.lateral > 0)
s["sum_error"] = s.initial + s.input - s.closing - s.lateral - s["return"] - s.deep
s["scale_m"] = s.depth / 1000 + s.input / s.hours
# Per substep at most two incident exchanges and soil addition per layer, plus
# hourly redistribution and withdrawal. Sum thickness bounds all layer stocks.
s["round_bound_m"] = (4 * s.steps + 8 * s.hours) * eps(s) * s.scale_m
assert (s.max_error <= s.round_bound_m).all()
assert (s.max_excess <= 1e-6 + eps(s) * s.scale_m).all()  # inherited output rule
assert s.deep.eq(0).all()
save(s, "comparison")
for name in ["layers", "same_hour"]:
    g = read(name)
    groups = ["mode", "case", "split", "rule", "n", "hour"]
    assert not g.duplicated(groups + ["layer"]).any()
    g["asc"] = g.up + g.back
    g["balance"] = (
        g.opening
        + g.direct
        + g.down.shift(1, fill_value=0).where(g.layer > 1, 0)
        + g.asc.shift(-1, fill_value=0).where(g.layer < 6, 0)
        - g.down
        - g.asc
        - g.debit
        - g.overflow
        - g.closing
    )
    g["tol"] = (4 * g.n + 8) * eps(g) * (g.dz + g.direct)
    assert (g.balance.abs() <= g.tol).all(), g.iloc[(g.balance.abs() / g.tol).argmax()]
    assert not ((g.debit > 0) & (g.eligible == 0)).any()
    g["abs_error"] = g.balance.abs()
    save(
        g.groupby(["mode", "rule", "n"])[["abs_error", "tol"]].max().reset_index(),
        "check_" + name,
    )
    if name == "same_hour":
        save(g[g.hour.isin([1, 42, 43, 44, 59, 66, 70, 74, 80, 307])], "snapshots")
    else:
        x = g.query("rule=='control' and n==1")
        for m in "SD":
            y = x[x["mode"] == m]
            print(
                m,
                "first down by split",
                y[y.down > 0].groupby("split").hour.min().to_dict(),
            )
        times = x[x.down > 0].groupby("mode").hour.min()
        save(
            x[
                (x.hour == 1)
                | (x.hour == x["mode"].map(times))
                | x.hour.isin([42, 43, 44, 59, 66, 70, 74, 307])
            ],
            "first",
        )
        save(
            g[g.debit > 0].groupby(["mode", "split", "rule", "n"], sort=False).head(1),
            "onsets",
        )
    del g
x = read("time")
x["us"] = x.seconds * 1e6 / x.hours
x = x.groupby(["mode", "rule", "n"]).us.agg(["min", "median", "max"]).reset_index()
x["relative"] = x["median"] / x["mode"].map(
    x.query("rule=='control' and n==1").set_index("mode")["median"]
)
save(x, "runtime")
b = pd.read_csv(o / "blackwood.csv")
keys = ["mode", "hill", "year", "day", "ofe", "hour"]
k = read("matched")
assert len(k) == 8640 and k.missing_et.eq(0.0).all()
assert not k.duplicated(keys + ["rule", "n"]).any()
assert (k.residual.abs() < (4 * k.n + 8) * eps(k) * (1 + k.input)).all()
k["gross_m3"] = k.lat * k.area
k["toe"] = k.ofe == k.groupby("hill").ofe.transform("max")
k["toe_m3"] = k.gross_m3.where(k.toe, 0.0)
k["shallow"] = k.eligible.eq(1) & k.lat.gt(0)
k["shallow_m3"] = k.gross_m3.where(k.shallow, 0.0)
k["shallow_toe_m3"] = k.toe_m3.where(k.shallow, 0.0)
k["overflow_m3"] = k.overflow * k.area
k["deep_m3"] = k.deep * k.area
k["updates"] = 1
measures = [
    "updates",
    "shallow",
    "gross_m3",
    "toe_m3",
    "shallow_m3",
    "shallow_toe_m3",
    "overflow_m3",
    "deep_m3",
]
save(
    k.groupby(["mode", "hill", "year", "ofe", "rule", "n"])[measures]
    .sum()
    .reset_index(),
    "matched_sums",
)
base = k[k.rule == "control"]
save(base.groupby(["mode", "year"])[measures].sum().reset_index(), "actual")
save(k[k.hour.isin([13, 14, 15]) & k.year.eq(2005)], "may_examples")
cal = Path("raw")
h = pd.read_csv(cal / "hourly.csv.gz").rename(columns={"model": "mode"})
h = h[h["mode"].isin(["D", "S"])]
f = pd.read_csv(cal / "ofe.csv.gz").rename(columns={"model": "mode"})
f = f[f["mode"].isin(["D", "S"])]
grp = ["mode", "hill", "ofe"]
h = h.merge(f[grp + ["toe", "lat_m3"]], on=grp, validate="many_to_one")
r = base[base.year == 2005].merge(
    h, on=grp + ["hour"], validate="one_to_one", suffixes=("", "_archive")
)
assert len(r) == 192
for a, c in [
    ("lat", "lat_archive"),
    ("overflow", "ret"),
    ("deep", "deep_archive"),
    ("input", "input_archive"),
]:
    assert (
        (r[a] - r[c]).abs() <= eps(r) * (r[a].abs() + r[c].abs()) + 1e-11 * r[c].abs()
    ).all()
assert (r.eligible == r["mask"]).all()
h["gross_m3"] = h.lateral_out_m3
h["toe_m3"] = h.gross_m3.where(h.toe, 0)
h["shallow"] = h["mask"].eq(1) & h.lat.gt(0)
h["shallow_m3"] = h.gross_m3.where(h.shallow, 0)
h["shallow_toe_m3"] = h.toe_m3.where(h.shallow, 0)
h["updates"] = 1
save(h.groupby("mode")[measures[:6]].sum().reset_index(), "archive")
# Match gross hourly sums with OFE close at output precision.
r = (
    h.groupby(grp)
    .agg(gross=("gross_m3", "sum"), daily=("lat_m3", "first"))
    .reset_index()
)
assert (
    (r.gross - r.daily).abs() <= (24 * eps(r) + 1e-10) * (r.daily.abs() + r.gross.abs())
).all()
summary = read("perch")
assert (summary.residual.abs() <= (4 * summary.n + 8) * eps(summary) * 0.916).all()
summary["top"] = summary.donor == 1
save(
    summary.groupby(["mode", "rule", "barrier", "n"])[
        [
            "top",
            "blocked_perch",
            "upper_debit",
            "lat",
            "return",
            "deep",
            "cross23",
            "cross34",
        ]
    ]
    .sum()
    .reset_index(),
    "perch",
)
for m in "SD":
    g = s[s["mode"] == m]
    print(m, "worst residual", g.max_error.max(), "hourly", g[g.n == 1].max_error.max())
    print(x[(x["mode"] == m) & x.n.eq(1)].round(3).to_string(index=False))
# Identify the first water-limited transfer after the two upper layers have
# received FC (42 mm) and the first laterally supporting saturation.
d = read("layers")
d = d[(d.rule == "control") & (d.layer == 2) & (d.n == 1)].copy()
d["available_hourly"] = (d.opening + d.direct - d.fc) / 24.0
d["deviation"] = abs(d.down - d.available_hourly)
# The CSV uses shortest f32 representations for soil properties in both modes.
# Allow the f32 FC representation uncertainty and 5 depth operations per step.
d["resolution"] = (
    np.finfo("float32").eps * d.fc + 5 * eps(d) * (d.opening + d.direct + d.fc)
) / 24.0
g = ["mode", "split"]


def first(q):
    return q.groupby(g, sort=False).head(1)


save(
    pd.concat(
        [
            first(d[(d.hour > 42) & (d.deviation <= d.resolution)]).assign(
                event="availability"
            ),
            first(d[d.sat >= 1]).assign(event="full"),
        ]
    ),
    "limits",
)
