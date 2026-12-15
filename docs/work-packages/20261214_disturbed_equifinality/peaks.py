"""Measure matched peaks, unfiltered maxima and within-day return timing."""

import ast
import sys
from pathlib import Path

import numpy as np
import pandas as pd

work = Path(sys.argv[1])
report = work / "report"
days = pd.date_range("2000", "2099-12-31")
cases = pd.read_csv(work / "cases.csv").query("id==representative")
annual = []
shared = []
full = []
detail = []
for i in cases.id:
    a = np.load(work / f"april/{i}/result.npz")
    b = np.load(work / f"forest-now/{i}/result.npz")
    log = work / f"hourly/{i}.csv"
    trace = np.loadtxt(log, delimiter=",", comments=("detail", "shape"))
    assert trace.shape[1] == 48
    idx = np.flatnonzero(a["rust"][:, 0] > 0)
    assert np.array_equal(days[idx].year, trace[:, 0]) and np.array_equal(
        days[idx].dayofyear, trace[:, 1]
    )
    np.testing.assert_allclose(
        trace[:, 24:].sum(axis=1), trace[:, 5], rtol=2e-6, atol=1e-9
    )
    t = pd.DataFrame(
        {
            "date": days,
            "id": i,
            "april": a["old"][:, 1],
            "forest": b["old"][:, 1],
            "rust": a["rust"][:, 1],
        }
    )
    annual.append(
        t.groupby(t.date.dt.year.rename("year"))[["april", "forest", "rust"]]
        .max()
        .reset_index()
        .assign(id=i)
    )
    full.append(t.loc[t[["april", "forest", "rust"]].max(axis=1) > 0])
    pos = t.iloc[idx].copy()
    pos["group"] = np.select(
        [trace[:, 5] == 0, trace[:, 4] == 0], ["storm", "return"], default="mixed"
    )
    for name, j, mult in [
        ("storm_mm", 4, 1000),
        ("return_mm", 5, 1000),
        ("peak_return", 6, 1000),
        ("peak_storm", 7, 3.6e6),
        ("fin", 8, 1000),
        ("hours", 9, 1 / 3600),
        ("prcp", 10, 1000),
        ("peak_input", 11, 3.6e6),
        ("storage", 12, 1000),
        ("melt", 13, 1),
        ("mixed_branch", 14, 1),
        ("early_mm", 19, 1000),
        ("early_peak", 20, 1000),
        ("late_mm", 22, 1000),
        ("late_peak", 23, 1000),
    ]:
        pos[name] = trace[:, j] * mult
    pos["runoff"] = a["rust"][idx, 0]
    pos["old_runoff"] = a["old"][idx, 0]
    eligible = np.isfinite(trace[:, 15])
    for k in [15, 18, 21]:
        np.testing.assert_allclose(
            trace[eligible, k], trace[eligible, 8], rtol=3e-6, atol=1e-10
        )
    if i == 42:
        d = pos[pos.date == "2065-04-12"].iloc[0]
        for line in log.read_text().splitlines():
            if line.startswith("detail,"):
                _, n, values = line.split(",", 2)
                bins, returns = ast.literal_eval(values)
                v = np.array(bins) * d.fin / sum(bins)
                if n == "0":
                    v = np.full(24, d.fin / 24)
                if n == "2":
                    v = np.roll(v, 24 - int(np.ceil(d.hours)))
                detail.append(
                    pd.DataFrame(
                        {
                            "hour": range(1, 25),
                            "schedule": ["uniform", "early", "late"][int(n)],
                            "input_mm": v,
                            "return_mm": np.array(returns) * 1000,
                        }
                    )
                )
    shared.append(pos[(pos.april > 0) & (pos.rust > 0)])


def save(name, t):
    t.to_csv(report / f"{name}.csv", index=False, float_format="%.12g")


annual = pd.concat(annual, ignore_index=True)
maxima = annual.groupby("id")[["april", "forest", "rust"]].max()
common = pd.concat(shared, ignore_index=True)
full = pd.concat(full, ignore_index=True)
assert len(common) == ((full.april > 0) & (full.rust > 0)).sum()
save("annual", annual)
save("hourly42", pd.concat(detail))
save("days42", common[common.id == 42].nlargest(20, "april"))
common.to_pickle(work / "paired.pkl")
rows = []
for label, sample in [
    ("annual", annual),
    ("maximum", maxima),
    ("paired", common),
    *list(common.groupby("group")),
    ("all positive", full),
]:
    for model in ["april", "forest", "rust"]:
        x = sample[model]
        if label == "all positive":
            x = x[x > 0]
        rows.append(
            dict(
                sample=label,
                model=model,
                n=len(x),
                **{
                    f"p{j}": x.quantile(j / 100)
                    for j in [25, 50, 75, 90, 95, 99, 99.9, 100]
                },
            )
        )
save("percentiles", pd.DataFrame(rows))
sub = common[(common.mixed_branch == 1) & common.early_peak.notna()]
sens = []
for name, v in [
    ("all", sub),
    *list(sub.groupby("group")),
    ("top1_old", sub[sub.april >= common.april.quantile(0.99)]),
    ("top1_new", sub[sub.rust >= common.rust.quantile(0.99)]),
]:
    for col in [
        "peak_return",
        "early_peak",
        "late_peak",
        "return_mm",
        "early_mm",
        "late_mm",
        "peak_input",
        "hours",
        "april",
        "rust",
    ]:
        x = v[col]
        sens.append(
            {
                "sample": name,
                "measure": col,
                "n": len(x),
                "p50": x.median(),
                "p95": x.quantile(0.95),
                "p99": x.quantile(0.99),
                "total": x.sum(),
            }
        )
    print(
        name,
        len(v),
        sum(v.early_peak > v.peak_return),
        sum(v.early_peak > 2 * v.peak_return),
        sum(v.late_peak > 2 * v.peak_return),
    )
save("timing", pd.DataFrame(sens))
print(
    "old top 1%",
    common[common.april >= common.april.quantile(0.99)].group.value_counts(),
)
