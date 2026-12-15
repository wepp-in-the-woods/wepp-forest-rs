"""Separate daily peak, hourly sediment and travel effects at fixed and evolving width."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root, old, data = map(Path, sys.argv[1:])
pkg = Path(__file__).resolve().parent
sys.path.insert(0, str(pkg.parent / "20261214_disturbed_equifinality"))
from run import native

out = root / "report"
out.mkdir(exist_ok=True)
dates = pd.date_range("2000", "2099-12-31")
cases = pd.read_csv(data / "cases.csv").query("id==representative")
ids = cases.id.to_list()
assert len(ids) == 60
arms = ["day", "travel", "byhour", "both"]
hist = []
fixed = []
profiles = []
large = []
grid = []
samples = []
hours = []
tail = []


def save(a, name):
    pd.DataFrame(a).to_csv(out / f"{name}.csv", index=False, float_format="%.12g")


for i in ids:

    def read(name, i=i):
        return pd.read_parquet(root / name / f"{i}.parquet")

    a = read("day16")
    prev = pd.read_parquet(old / f"{i}/control.parquet")
    oct10 = native(old / f"261010/{i}", 2000, 2100)
    profiles.append(
        {"id": i, "oct10": oct10[:, 2].sum(), "rust": prev.sed_leave_kg_m.sum()}
    )
    uniform = read("uniform16")
    extra = read("tail16")
    pd.testing.assert_frame_equal(
        a[a.active == 1], extra[extra.active == 1], check_exact=True
    )
    g = extra[extra.active == 0]
    tail.append(
        {
            "id": i,
            "water_mm": g.outlet_mm.sum(),
            "largest_mm": g.outlet_mm.max(),
            "active_dates": (g.travel > 0).sum(),
            "delivery_kg_m": g.travel.sum(),
        }
    )
    for n in [8, 16, 32]:
        d = a if n == 16 else read(f"day{n}")
        assert np.array_equal(d.day, a.day)
        diff = (d.both - a.both).abs()
        grid.append(
            {
                "id": i,
                "cells": n,
                "travel": d.travel.sum(),
                "both": d.both.sum(),
                "max_delta_kg_m": diff.max(),
                "date": dates[diff.idxmax()],
                "max_peak_delta_mm_h": (d.travel_peak - a.travel_peak).abs().max(),
                "water_error_mm": d.water_error_mm.abs().max(),
            }
        )
    z = a[a.generated_mm > 0].copy()
    z["id"] = i
    z["date"] = dates[z.index]
    z["source"] = np.select(
        [z.return_mm == 0, z.direct_mm == 0], ["direct", "return"], default="mixed"
    )
    z["oct10"] = oct10[z.index, 2]
    z["control"] = prev.sed_leave_kg_m
    z["control_peak"] = prev.peak_mm_h
    z["common_return"] = (
        (prev.return_mm > 0) & (prev.direct_mm == 0) & (z.source == "return")
    )
    z["uniform_day"] = uniform.day
    z["uniform_hours"] = uniform.byhour
    z["uniform_both"] = uniform.both
    samples.append(z)
    for v, d in [("uniform", uniform), ("timed", a)]:
        for name in [*arms, "no_rill", "no_inter"]:
            fixed.append(
                {
                    "id": i,
                    "soil": v,
                    "arm": name,
                    "kg_m": d[name].sum(),
                    "events": (d[name] > 0).sum(),
                }
            )
    for name in arms:
        d = a if name == "day" else read(f"{name}16")
        routed = name in ("travel", "both")
        mass = d[name]
        q = d.outlet_mm if routed else d.generated_mm
        peak = d.travel_peak if routed else d.peak
        if name == "day":
            closing = pd.read_parquet(old / f"{i}/hourly.parquet")
            sed_res = closing.detachment_kg_m - closing.deposition_kg_m - mass
        else:
            tag = "hr" if name == "byhour" else name
            sed_res = d[tag + "_det"] - d[tag + "_dep"] - mass
        water = d.error + (d.water_error_mm if routed else 0.0)
        hist.append(
            {
                "id": i,
                "arm": name,
                "generated_mm": d.generated_mm.sum(),
                "outlet_mm": q.sum(),
                "last_storage_mm": d.storage_mm.iloc[-1] if routed else 0.0,
                "sed_kg_m": mass.sum(),
                "events": (mass > 0).sum(),
                "peak_mm_h": peak.max(),
                "peak_date": dates[peak.idxmax()],
                "water_abs_max_mm": water.abs().max(),
                "water_signed_mm": water.sum(),
                "routing_abs_max_mm": d.water_error_mm.abs().max(),
                "sed_abs_max_kg_m": sed_res.abs().max(),
                "width_changes": (d.width != a.width).sum(),
            }
        )
        assert sed_res.abs().max() < 1e-10 and d.water_error_mm.abs().max() < 1e-10
        for ref, vals in [
            ("261010", oct10),
            ("rust", prev[["runoff_mm", "peak_mm_h", "sed_leave_kg_m"]].to_numpy()),
            ("hourly", a[["generated_mm", "peak", "day"]].to_numpy()),
        ]:
            for j, (metric, series) in enumerate(
                [("runoff_mm", q), ("peak_mm_h", peak), ("sed_kg_m", mass)]
            ):
                delta = series - vals[:, j]
                k = delta.abs().idxmax()
                large.append(
                    {
                        "id": i,
                        "arm": name,
                        "reference": ref,
                        "quantity": metric,
                        "date": dates[k],
                        "reference_value": vals[k, j],
                        "value": series.iloc[k],
                        "delta": delta.iloc[k],
                    }
                )
    if i in [60, 93, 42, 4, 20, 44]:
        date = {93: "2088-02-10", 44: "2079-07-16"}.get(i, "2065-04-12")
        for line in (root / f"day16/{i}.log").read_text().splitlines():
            if line.startswith("BIN,"):
                _, v, *values = line.split(",")
                hours.append([i, date, v, *map(float, values)])
save(hist, "histories")
save(large, "largest")
save(fixed, "fixed")
save(tail, "carry")
save(grid, "grid")
bins = pd.DataFrame(
    hours,
    columns=[
        "id",
        "date",
        "run",
        "hour",
        "direct_mm",
        "generated_return_mm",
        "flow_mm",
        "shear_pa",
        "critical_pa",
        "sed_kg_m",
        "width_m",
    ],
)
save(bins, "hours")
x = pd.concat(samples, ignore_index=True)
x.to_pickle(root / "days.pkl")
measures = [
    "day",
    "no_rill",
    "no_inter",
    "travel",
    "byhour",
    "both",
    "inter",
    "hr_inter",
]
agg = x.groupby(["source", "melt_flag"])[measures].sum()
agg["n"] = x.groupby(["source", "melt_flag"]).size()
for v in arms:
    agg[v + "_events"] = x.groupby(["source", "melt_flag"])[v].apply(
        lambda s: (s > 0).sum()
    )
save(agg.reset_index(), "sources")
select = x[x.common_return].copy()
c = select.groupby("melt_flag")[
    ["oct10", "control", "uniform_day", "uniform_hours", "uniform_both", *measures]
].sum()
c["n"] = select.groupby("melt_flag").size()
save(c.reset_index(), "common")
event = x.merge(
    bins[["id", "date"]]
    .drop_duplicates()
    .assign(date=lambda b: pd.to_datetime(b.date)),
    on=["id", "date"],
)
for row in event.itertuples():
    h = bins[bins.id == row.id]
    np.testing.assert_allclose(h[h.run == "hours"].sed_kg_m.sum(), row.byhour)
    np.testing.assert_allclose(h[h.run == "both"].sed_kg_m.sum(), row.both)
save(event, "examples")
print(
    "fixed",
    pd.DataFrame(fixed).groupby(["soil", "arm"])[["kg_m", "events"]].sum().to_string(),
)
t = pd.DataFrame(hist)
summary = (
    cases.set_index("id")[["texture", "vegetation", "severity"]]
    .join(pd.DataFrame(profiles).set_index("id"))
    .join(t.pivot(index="id", columns="arm", values="sed_kg_m"))
)
assert summary.notna().all().all()
summary["both_minus_oct10"] = summary.both - summary.oct10
save(summary.reset_index(), "profiles")
print(
    "evolving",
    t.groupby("arm")[
        [
            "generated_mm",
            "outlet_mm",
            "last_storage_mm",
            "sed_kg_m",
            "events",
            "width_changes",
        ]
    ]
    .sum()
    .to_string(),
)
print(
    "maximum",
    t.groupby("arm")[
        [
            "water_abs_max_mm",
            "routing_abs_max_mm",
            "water_signed_mm",
            "sed_abs_max_kg_m",
        ]
    ]
    .agg(lambda s: s.abs().max())
    .to_string(),
)
print("off gate", pd.DataFrame(tail).sum().to_string())
print("grid", pd.DataFrame(grid).groupby("cells")[["travel", "both"]].sum().to_string())
print("common", c.to_string())
print(
    "examples",
    event[
        [
            "id",
            "day",
            "travel",
            "byhour",
            "both",
            "peak",
            "travel_peak",
            "wet_hours",
            "erosive_hours",
        ]
    ].to_string(),
)
