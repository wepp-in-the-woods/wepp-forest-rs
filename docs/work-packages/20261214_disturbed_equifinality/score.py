"""Report single-slope fits. Keep identical treatments out of pooled counts."""

import sys
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from run import native

eq = Path(sys.argv[1])
out = eq / "report"
out.mkdir(exist_ok=True)
dates = pd.date_range("2000", "2099-12-31")
split = dates.get_loc("2050-01-01")
factors = 2 ** (np.arange(-2, 3) / 2)
design = (
    pd.DataFrame(product(factors, repeat=3), columns=["ki", "kr", "shear"])
    .rename_axis("trial")
    .reset_index()
)
assert (design.iloc[62, 1:] == 1).all()
cases = pd.read_csv(eq / "cases.csv")
metrics = []
fits = []
comparisons = []
mix = []
swaps = []


def audit(i, label, x, rs, mask):
    for k, measure in enumerate(["q_mm", "peak_mm_h", "sed_kg_m"]):
        j = np.argmax(np.where(mask, abs(x[:, k] - rs[:, k]), -1))
        comparisons.append(
            {
                "id": i,
                "reference": label,
                "quantity": measure,
                "date": dates[j],
                "reference_value": x[j, k],
                "rust_value": rs[j, k],
                "difference": rs[j, k] - x[j, k],
            }
        )


def summarize(i):
    a = np.load(eq / f"april/{i}/result.npz")
    o, r, g = a["old"], a["rust"], a["grid"]
    current = np.load(eq / f"forest-now/{i}/result.npz")
    assert np.array_equal(r, current["rust"])
    f = current["old"]
    fg = current["grid"]
    ok_f = np.isfinite(fg[:, 2])
    fs = r.copy()
    fi = fg[ok_f, 0].astype(int)
    fs[fi, 2] = fg[ok_f, 2]
    fs[fi, 1] = f[fi, 1]
    before = native(eq / f"f24c957e/results/{i}", 2000, 2100)
    after = native(eq / f"803db032/results/{i}", 2000, 2100)
    for k, metric in enumerate(["q_mm", "peak_mm_h", "sed_kg_m"]):
        j = abs(before[:, k] - after[:, k]).argmax()
        agg = np.max if k == 1 else np.sum
        mix.append(
            {
                "id": i,
                "metric": metric,
                "before": agg(before[:, k]),
                "after": agg(after[:, k]),
                "days_changed": (before[:, k] != after[:, k]).sum(),
                "date": dates[j],
                "before_day": before[j, k],
                "after_day": after[j, k],
            }
        )
    idx = g[:, 0].astype(int)
    valid = np.isfinite(g[:, 2])
    s = r.copy()
    s[idx[valid], 2] = g[valid, 2]
    s[idx[valid], 1] = o[idx[valid], 1]
    ok = np.isin(np.arange(len(r)), idx[valid])
    same = ok & (o[:, 0] > 0) & (abs(r[:, 0] - o[:, 0]) <= 0.01 * o[:, 0])
    rec = {"id": i}
    for model, data in [
        ("april", o),
        ("forest", f),
        ("rust", r),
        ("swap", s),
        ("forest_swap", fs),
    ]:
        if model != "rust":
            audit(i, model, data, r, np.ones(len(r), bool))
        rec[model + "_mm"] = data[:, 0].sum()
        rec[model + "_max_mm_h"] = data[:, 1].max()
        rec[model + "_kg_m"] = data[:, 2].sum()
        rec[model + "_fit"] = data[:split, 2].sum()
        rec[model + "_test"] = data[split:, 2].sum()
    metrics.append(rec)
    for label, mask in [("eligible", ok), ("volume_within_1pct", same)]:
        for portion, ind in [
            ("all", mask),
            ("before", mask & (dates.year < 2050)),
            ("after", mask & (dates.year >= 2050)),
        ]:
            row = {"id": i, "group": label, "period": portion, "days": ind.sum()}
            for model, data in [("april", o), ("rust", r), ("swap", s)]:
                row[model + "_kg_m"] = data[ind, 2].sum()
                row[model + "_abs_err"] = abs(data[ind, 2] - o[ind, 2]).sum()
            swaps.append(row)
    trial = design.copy()
    trial.insert(0, "id", i)
    trial["fit"] = g[idx < split, 3:].sum(axis=0)
    trial["test"] = g[idx >= split, 3:].sum(axis=0)
    pred = np.zeros((len(dates) - split, 125))
    pred[idx[idx >= split] - split] = g[idx >= split, 3:]
    if i == 42:
        alt = np.zeros(len(dates))
        alt[idx] = g[:, 3 + 60]
        trace = pd.DataFrame(
            {
                "date": dates,
                "parent_peak": before[:, 1],
                "mixpeak": after[:, 1],
                "parent_kg_m": before[:, 2],
                "mix_kg_m": after[:, 2],
                "april_mm": o[:, 0],
                "rust_mm": r[:, 0],
                "forest_mm": f[:, 0],
                "april_peak": o[:, 1],
                "rust_peak": r[:, 1],
                "forest_peak": f[:, 1],
                "april_kg_m": o[:, 2],
                "forest_kg_m": f[:, 2],
                "rust_kg_m": r[:, 2],
                "swapped_kg_m": s[:, 2],
                "half_shear_kg_m": alt,
            }
        )
        trace.loc[trace.filter(regex="_kg_m$").max(axis=1) > 0].to_csv(
            out / "hill42.csv", float_format="%.12g", index=False
        )
    for name, ref in [("rust", r), ("april", o)]:
        truth = ref[split:, 2]
        active = truth > 0
        obs = truth[active, None]
        trial[name + "_positive"] = active.sum()
        trial[name + "_hits"] = (
            (pred[active] >= 0.5 * obs) & (pred[active] <= 1.5 * obs)
        ).sum(axis=0)
        trial[name + "_extra"] = (pred[~active] > 0).sum(axis=0)
        trial[name + "_abs_err"] = np.abs(pred - truth[:, None]).sum(axis=0)
    fits.append(trial)


for i in sorted(cases.representative.unique()):
    summarize(i)
for row in cases.query("id!=representative").itertuples():
    for folder in ["april", "forest-now"]:
        assert (eq / f"{folder}/{row.id}/element.dat").read_bytes() == (
            eq / f"{folder}/{row.representative}/element.dat"
        ).read_bytes()


def save(name, df):
    df.to_csv(out / f"{name}.csv", index=False, float_format="%.12g")


m = pd.DataFrame(metrics)
scores = pd.concat(fits)
save("baseline", m)
save("mixpeak", pd.DataFrame(mix))
save("largest", pd.DataFrame(comparisons))
save("swaps", pd.DataFrame(swaps))
save("grid", scores)
summary = []
for name in ["april", "rust"]:
    for row in m.itertuples():
        ref = getattr(row, name + "_fit")
        ref2 = getattr(row, name + "_test")
        data = scores[scores.id == row.id].copy()
        assert np.isclose(data.loc[data.trial == 62, "fit"].iloc[0], row.rust_fit)
        if min(ref, ref2) == 0:
            continue
        data["error"] = abs(data.fit / ref - 1)
        data["within"] = abs(data.test / ref2 - 1) <= 0.1
        data["hit_rate"] = data[name + "_hits"] / data[name + "_positive"]
        data["test_ratio"] = data.test / ref2
        match = data[data.error <= 0.1]
        best = data.sort_values(["error", "trial"]).iloc[0]
        default = data[data.trial == 62].iloc[0]
        summary.append(
            {
                "id": row.id,
                "target": name,
                "default_fit": default.error <= 0.1,
                "default_test": default.within,
                "default_hit": default.hit_rate,
                "closest": int(best.trial),
                "closest_test": best.test_ratio,
                "closest_hit": best.hit_rate,
                "matches": len(match),
                "transfer": match.within.sum(),
                "pairs": len(match[["kr", "shear"]].drop_duplicates()),
                "least_test": match.test_ratio.min(),
                "most_test": match.test_ratio.max(),
                "min_hit": match.hit_rate.min(),
                "max_hit": match.hit_rate.max(),
                "min_transfer_hit": match.loc[match.within, "hit_rate"].min(),
            }
        )
save("matches", pd.DataFrame(summary))
for name, vals in [
    ("april", m.april_kg_m),
    ("forest", m.forest_kg_m),
    ("rust", m.rust_kg_m),
    ("swap", m.swap_kg_m),
]:
    expanded = cases.merge(
        pd.DataFrame({"representative": m.id, "val": vals})
    ).sort_values(["texture", "vegetation", "severity"])
    print(
        name,
        "ordered",
        np.all(np.diff(expanded.val.to_numpy().reshape(-1, 4)) >= 0, axis=1).sum(),
    )
shared = []
for ref in ["april", "rust"]:
    data = scores.merge(m)
    data = data.loc[(data[ref + "_fit"] > 0) & (data[ref + "_test"] > 0)].copy()
    data["fit_error"] = abs(data.fit / data[ref + "_fit"] - 1)
    data["test_error"] = abs(data.test / data[ref + "_test"] - 1)
    for tol in [0.05, 0.10, 0.20]:
        data["match"] = data.fit_error <= tol
        data["transfer"] = data.match & (data.test_error <= tol)
        counts = data.groupby("trial")[["match", "transfer"]].sum().reset_index()
        counts["tolerance"] = tol
        counts["target"] = ref
        shared.append(counts)
save("shared", pd.concat(shared))
