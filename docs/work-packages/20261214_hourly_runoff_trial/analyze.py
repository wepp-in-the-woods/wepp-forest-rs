"""Compare the first October MIXPEAK release to the new full-history trials."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

pkg = Path(__file__).resolve().parent
sys.path.insert(0, str(pkg.parent / "20261214_disturbed_equifinality"))
from run import native

root, inputs = map(Path, sys.argv[1:])
out = root / "report"
out.mkdir(exist_ok=True)
trials = ["control", "aggregate", "timing", "hourly", "late", "direct"]
models = ["260430", "261010", "261029", "forest", *trials]
dates = pd.date_range("2000", "2099-12-31")
ids = pd.read_csv(inputs / "cases.csv").representative.unique()
rain = pd.read_pickle(inputs / "peak-days.pkl")
assert len(rain) == 46745
hist = []
feedback = []
diffs = []
pairs = []
examples = []
events = [(42, "2065-04-12"), (93, "2088-02-10"), (44, "2079-07-16")]
fields = ["runoff_mm", "peak_mm_h", "sed_leave_kg_m"]


def save(df, name):
    df.to_csv(out / f"{name}.csv", index=False, float_format="%.12g")


for i in ids:
    t = {v: pd.read_parquet(root / f"{i}/{v}.parquet") for v in trials}
    base = t["control"]
    for a, b in [("control", "aggregate"), ("timing", "hourly"), ("hourly", "direct")]:
        # Erosion carries rill width into the next day's hydraulics.
        left, right = t[a], t[b]
        delta = right.runoff_mm - left.runoff_mm
        q = np.flatnonzero(delta)
        w = np.flatnonzero(left.rill_width_m != right.rill_width_m)
        if len(q):
            assert len(w) and w[0] < q[0], (i, a, b, q[:1], w[:1])
        j = delta.abs().idxmax()
        feedback.append(
            {
                "id": i,
                "before": a,
                "after": b,
                "first_width": dates[w[0]] if len(w) else None,
                "first_q": dates[q[0]] if len(q) else None,
                "days": len(q),
                "date": dates[j],
                "before_mm": left.runoff_mm.iloc[j],
                "after_mm": right.runoff_mm.iloc[j],
                "delta_mm": delta.iloc[j],
                "total_delta_mm": delta.sum(),
            }
        )
    values = {v: d[fields].to_numpy() for v, d in t.items()}
    with np.load(inputs / f"april/{i}/result.npz") as f:
        np.testing.assert_array_equal(values["control"], f["rust"])
        values["260430"] = f["old"]
    values["forest"] = np.load(inputs / f"forest-now/{i}/result.npz")["old"]
    for v in ["261010", "261029"]:
        values[v] = native(root / v / str(i), 2000, 2100)
    oct9 = native(inputs / f"803db032/results/{i}", 2000, 2100)
    np.testing.assert_array_equal(oct9, values["261010"])
    g = rain[rain.id == i][["id", "date", "peak_input", "group", "open_peak"]].copy()
    ix = dates.get_indexer(g.date)
    assert (ix >= 0).all()
    for v in models:
        x = values[v]
        g[v] = x[ix, 1]
        row = {
            "id": i,
            "model": v,
            "q_mm": x[:, 0].sum(),
            "peak_mm_h": x[:, 1].max(),
            "sed_kg_m": x[:, 2].sum(),
            "sed_days": (x[:, 2] > 0).sum(),
            "q_days": (x[:, 0] > 0).sum(),
        }
        if v in t:
            d = t[v]
            water = d.precipitation_mm - d[
                [
                    "qofe_mm",
                    "lateral_flow_mm",
                    "tile_mm",
                    "transpiration_mm",
                    "evaporation_mm",
                    "deep_percolation_mm",
                    "storage_change_mm",
                    "winter_trace_mm",
                ]
            ].sum(axis=1)
            sed = d.detachment_kg_m - d.deposition_kg_m - d.sed_leave_kg_m
            row.update(
                water_signed_mm=water.sum(),
                water_abs_max_mm=water.abs().max(),
                water_abs_mean_mm=water.abs().mean(),
                water_date=dates[water.abs().idxmax()],
                sed_abs_max_kg_m=sed.abs().max(),
                direct_mm=d.direct_mm.sum(),
                return_mm=d.return_mm.sum(),
                lateral_mm=d.lateral_flow_mm.sum(),
                deep_mm=d.deep_percolation_mm.sum(),
                et_mm=(d.evaporation_mm + d.transpiration_mm).sum(),
                det_kg_m=d.detachment_kg_m.sum(),
                dep_kg_m=d.deposition_kg_m.sum(),
            )
            if v in ["aggregate", "hourly", "late"]:
                np.testing.assert_allclose(
                    d.peak_mm_h, d.hourly_mm_h, rtol=4 * np.finfo("f").eps
                )
                assert (
                    d.hourly_mm_h <= d.runoff_mm * (1 + 27 * np.finfo("f").eps)
                ).all()
                assert (
                    24 * d.hourly_mm_h >= d.runoff_mm * (1 - 27 * np.finfo("f").eps)
                ).all()
        hist.append(row)
        for k, name in enumerate(fields):
            for ref in ["261010", "control"]:
                diff = x[:, k] - values[ref][:, k]
                j = np.abs(diff).argmax()
                diffs.append(
                    {
                        "id": i,
                        "model": v,
                        "reference": ref,
                        "field": name,
                        "date": dates[j],
                        "reference_value": values[ref][j, k],
                        "value": x[j, k],
                        "delta": diff[j],
                        "changed_days": np.count_nonzero(diff),
                    }
                )
        for num, dt in events:
            if num == i:
                j = dates.get_loc(dt)
                info = dict(id=i, date=dt, model=v, **dict(zip(fields, x[j])))
                if v in t:
                    info.update(
                        t[v]
                        .loc[
                            j,
                            [
                                "direct_mm",
                                "return_mm",
                                "peak_return_mm_h",
                                "hourly_mm_h",
                                "peak_hour",
                                "direct_peak_mm_h",
                            ],
                        ]
                        .to_dict()
                    )
                examples.append(info)
    pairs.append(g)
h = pd.DataFrame(hist)
save(h, "histories")
save(pd.DataFrame(feedback), "feedback")
save(pd.DataFrame(examples), "events")
save(pd.DataFrame(diffs), "differences")
p = pd.concat(pairs, ignore_index=True)
summary = []
for label, group in [
    ("all", p),
    ("legacy_above", p[p["260430"] > p.peak_input]),
    *list(p.groupby("group")),
]:
    for v in [*models, "open_peak"]:
        r = group[v]
        summary.append(
            {
                "sample": label,
                "model": v,
                "n": len(r),
                "median": r.median(),
                "p95": r.quantile(0.95),
                "p99": r.quantile(0.99),
                "maximum": r.max(),
                "above_rain": (r > group.peak_input).sum(),
                "above_twice": (r > 2 * group.peak_input).sum(),
                "above_five": (r > 5 * group.peak_input).sum(),
                "above_oct": (r > group["261010"]).sum(),
            }
        )
save(pd.DataFrame(summary), "peaks")
print(
    h.groupby("model")[
        [
            "q_mm",
            "sed_kg_m",
            "sed_days",
            "direct_mm",
            "return_mm",
            "deep_mm",
            "lateral_mm",
            "et_mm",
        ]
    ]
    .sum()
    .to_string()
)
print(
    h.groupby("model")[["water_abs_max_mm", "water_signed_mm", "sed_abs_max_kg_m"]]
    .max()
    .to_string()
)
p.to_pickle(root / "pairs.pkl")
