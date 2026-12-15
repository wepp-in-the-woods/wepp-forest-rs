"""Use a frozen precipitation selection. Separate event and outside-window errors."""

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "20261215_channel_armoring"))
from data import gauge, windows

base, work = [Path(x).resolve() for x in sys.argv[1:3]]
training = "training" in sys.argv
truth = gauge("black")
selected = int((work / "selected").read_text())
scores, events, balances = [], [], []
hill = {}


def score(case, pct, d, r, k, t, series):
    a = truth.copy()
    a["sim"] = series
    s = a[a.period.notna()]
    cut = s.obs_sed.quantile(0.95)
    np.testing.assert_array_equal(windows(s.obs_sed, cut), s.event)
    ids = windows(s.sim, cut)
    for part in ["fit"] if training else ["fit", "test"]:
        z = s[s.period == part]
        wet = z.event.gt(0)
        e = z[wet].groupby("event")[["sim", "obs_sed"]].sum()
        assert len(e) == (19 if part == "fit" else 17)
        ratio = e.sim / e.obs_sed
        assert z.sim.notna().all() and ratio.gt(0).all()
        outside = z[~wet]
        errors = [
            np.median(np.abs(np.log(ratio))),
            abs(np.log(z.sim.sum() / z.obs_sed.sum())),
            abs(np.log(outside.sim.sum() / outside.obs_sed.sum())),
        ]
        unmatched = [
            w
            for i, w in s.groupby(ids)
            if i and not w.event.any() and w.period.iloc[0] == part
        ]
        scores.append(
            {
                "case": case,
                "precip_pct": pct,
                "settling": d,
                "share": r,
                "K_factor": k,
                "shear_Pa": t,
                "period": part,
                "score": np.mean(errors),
                "median_log": errors[0],
                "hits": ratio.between(0.5, 1.5).sum(),
                "low": (ratio < 0.5).sum(),
                "high": (ratio > 1.5).sum(),
                "event_t": e.sim.sum() / 1000,
                "other_t": e.loc[e.obs_sed.nsmallest(len(e) - 2).index, "sim"].sum()
                / 1000,
                "outside_t": outside.sim.sum() / 1000,
                "unmatched": len(unmatched),
                "unmatched_t": sum(w.sim.sum() for w in unmatched) / 1000,
            }
        )
        for i, w in z[wet].groupby("event"):
            events.append(
                {
                    "case": case,
                    "period": part,
                    "event": i,
                    "start": w.index.min().date(),
                    "end": w.index.max().date(),
                    "obs_t": w.obs_sed.sum() / 1000,
                    "sim_t": w.sim.sum() / 1000,
                    "ratio": ratio[i],
                }
            )


def read(path):
    return pd.read_csv(path, float_precision="round_trip")


for p in (100, selected):
    root = base if p == 100 else work / f"p{p}"
    a = read(root / "routed/water_events.csv")
    score(f"daily{p}", p, None, None, 1, 19, a.outlet_sediment_kg.values)

for root in sorted(work.glob("q*_d*_r*_k*_t*")):
    pct, d, r, k, t = map(
        float, re.fullmatch(r"q(.+)_d(.+)_r(.+)_k(.+)_t(.+)", root.name).groups()
    )
    pct = int(pct)
    folder = root / "out"
    if training:
        if not (folder / "sediment_budget.csv").exists():
            continue
        b = pd.read_csv(folder / "sediment_budget.csv", nrows=2192)
        if len(b) < 2192 or pd.isna(b.outlet_kg.iloc[-1]):
            continue
        score(
            root.name,
            pct,
            d,
            r,
            k,
            t,
            pd.Series(b.outlet_kg.to_numpy(), index=truth.index[:2192]),
        )
        continue
    if not (root / "done").exists():
        raise RuntimeError(f"incomplete replay {root.name}")
    b = read(folder / "sediment_budget.csv")
    a = read(folder / "water_events.csv")
    src = base if pct == 100 else work / f"p{pct}"
    ref = read(src / "routed/water_events.csv")
    assert len(b) == len(truth) == 4749 and np.isfinite(b.values).all()
    np.testing.assert_array_equal(b.year, truth.index.year)
    np.testing.assert_array_equal(b.day, truth.index.dayofyear)
    for col in ("year", "day", "volume_m3", "peak_m3_s"):
        np.testing.assert_array_equal(a[col], ref[col])
    np.testing.assert_array_equal(a.outlet_sediment_kg, b.outlet_kg)
    np.testing.assert_array_equal(b.hills_kg, hill.setdefault(pct, b.hills_kg))
    z = read(folder / "bed_storage.csv")
    assert (
        len(z) == len(b) * 10 and (z >= 0).all().all() and np.isfinite(z.values).all()
    )
    tol = 16 * (306 + 144) * np.finfo(float).eps
    for origin in ("hill", "channel"):

        def field(name, z=z, origin=origin):
            return z[f"{name}_{origin}_kg"]

        op, cl, dep, rel, out, old, arr = map(
            field,
            ("opening", "closing", "deposited", "released", "out", "out_stored", "in"),
        )
        np.testing.assert_array_equal(
            op, z.groupby(["element", "class"])[cl.name].shift(fill_value=0)
        )
        np.testing.assert_allclose(op + dep, cl + rel, rtol=tol, atol=0)
        np.testing.assert_allclose(
            op + arr + (z.fresh_kg if origin == "channel" else 0),
            cl + out,
            rtol=tol,
            atol=0,
        )
        assert (old <= out).all()
    m = z[z.element == 0].groupby(["year", "day"]).sum().reset_index()
    for key, nums in {
        "hills_kg": m.local_hill_kg,
        "outlet_kg": m.out_hill_kg + m.out_channel_kg,
        "detached_kg": m.fresh_kg,
        "deposited_kg": m.deposited_hill_kg + m.deposited_channel_kg,
        "released_kg": m.released_hill_kg + m.released_channel_kg,
    }.items():
        np.testing.assert_allclose(b[key], nums, rtol=tol, atol=0)
    opening = m.opening_hill_kg + m.opening_channel_kg
    close = m.closing_hill_kg + m.closing_channel_kg
    np.testing.assert_allclose(
        opening + b.hills_kg + b.detached_kg, close + b.outlet_kg, rtol=tol, atol=0
    )
    diff = a.outlet_sediment_kg - ref.outlet_sediment_kg
    j = diff.abs().idxmax()
    balances.append(
        {
            "case": root.name,
            "hills_t": b.hills_kg.sum() / 1000,
            "fresh_t": b.detached_kg.sum() / 1000,
            "release_t": b.released_kg.sum() / 1000,
            "dep_t": b.deposited_kg.sum() / 1000,
            "bed_t": close.iloc[-1] / 1000,
            "export_t": b.outlet_kg.sum() / 1000,
            "hill_delivery_pct": 100 * m.out_hill_kg.sum() / b.hills_kg.sum(),
            "via_bed_t": (m.out_stored_hill_kg + m.out_stored_channel_kg).sum() / 1000,
            "max_error_kg": b.residual_kg.abs().max(),
            "max_diff_day": truth.index[j].date(),
            "daily_kg": ref.outlet_sediment_kg[j],
            "model_kg": a.outlet_sediment_kg[j],
        }
    )
    score(root.name, pct, d, r, k, t, b.outlet_kg.values)

s = pd.DataFrame(scores)
fit = s[
    (s.precip_pct == selected) & (s.period == "fit") & s.settling.notna()
].sort_values(["score", "case"])
print(
    fit[["case", "score", "hits", "event_t", "outside_t", "unmatched"]]
    .round(3)
    .to_string(index=False)
)
if not training:
    assert len(balances) == 41 and len(fit) == 37
    pick = fit.case.iloc[0]
    print("Selected", pick)
    (work / "best").write_text(pick)
    for name, rows in (("scores", scores), ("events", events), ("balances", balances)):
        pd.DataFrame(rows).to_csv(
            here / f"{name}.csv", index=False, float_format="%.12g"
        )
