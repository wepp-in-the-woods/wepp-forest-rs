"""Show supply and carryover during missed floods, smaller events and spring."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "20261215_channel_armoring"))
from data import gauge, unmatched

work = Path(sys.argv[1])
p = int((work / "selected").read_text())
pick = (work / "best").read_text()
scores = pd.read_csv(here / "scores.csv")
q = gauge("black")
wet = q[q.period == "test"]
large = wet.groupby("event").obs_sed.sum().drop(0).nlargest(2).index
dates = {
    "fit": q[q.period == "fit"].index,
    "test": wet.index,
    "observed": wet[wet.event > 0].index,
    "largest_two": wet[wet.event.isin(large)].index,
    "other_fifteen": wet[(wet.event > 0) & ~wet.event.isin(large)].index,
    "outside": wet[wet.event == 0].index,
    "feb86": wet.loc["1986-02-13":"1986-02-22"].index,
    "mar86": wet.loc["1986-03-06":"1986-03-11"].index,
    "mar91": wet.loc["1991-03-03":"1991-03-06"].index,
    "spring91": wet.loc["1991-05-27":"1991-06-17"].index,
}
load = []
annual = []
for case in scores.case.unique():
    if case.startswith("daily"):
        continue
    folder = work / case / "out"
    z = pd.read_csv(folder / "bed_storage.csv", float_precision="round_trip")
    a = z[z.element == 0].groupby(["year", "day"]).sum()
    a.index = q.index
    q["sim"] = a.out_hill_kg + a.out_channel_kg
    false = unmatched(q)
    days = {
        **dates,
        "unmatched": q.index[q.index.isin([d for idx in false for d in idx])],
    }
    if case == pick:
        for i, idx in enumerate(false):
            days[f"unmatched_{i + 1}"] = idx
    for label, idx in days.items():
        x = a.loc[idx]
        b = x.sum() / 1000
        row = {
            "case": case,
            "window": label,
            "days": len(idx),
            "start": idx.min().date() if len(idx) else None,
            "end": idx.max().date() if len(idx) else None,
            "gauge_t": q.obs_sed.loc[idx].sum() / 1000,
            "hills_t": b.local_hill_kg,
            "fresh_t": b.fresh_kg,
            "release_t": b.released_hill_kg + b.released_channel_kg,
            "dep_t": b.deposited_hill_kg + b.deposited_channel_kg,
            "export_t": b.out_hill_kg + b.out_channel_kg,
            "out_hill_t": b.out_hill_kg,
            "out_channel_t": b.out_channel_kg,
            "via_bed_t": b.out_stored_hill_kg + b.out_stored_channel_kg,
        }
        load.append(row)
    if case == pick:
        for (year, k), x in z[z.element == 0].groupby(["year", "class"]):
            b = x.sum() / 1000
            opening = (x.opening_hill_kg.iloc[0] + x.opening_channel_kg.iloc[0]) / 1000
            closing = (
                x.closing_hill_kg.iloc[-1] + x.closing_channel_kg.iloc[-1]
            ) / 1000
            supply = b.local_hill_kg + b.fresh_kg
            out = b.out_hill_kg + b.out_channel_kg
            np.testing.assert_allclose(
                opening + supply,
                closing + out,
                rtol=16 * len(x) * np.finfo(float).eps,
                atol=0,
            )
            annual.append(
                {
                    "year": year,
                    "particle": k,
                    "opening_t": opening,
                    "hills_t": b.local_hill_kg,
                    "fresh_t": b.fresh_kg,
                    "export_t": out,
                    "closing_t": closing,
                    "hill_stock_t": x.closing_hill_kg.iloc[-1] / 1000,
                    "release_t": b.released_hill_kg + b.released_channel_kg,
                    "dep_t": b.deposited_hill_kg + b.deposited_channel_kg,
                }
            )
for name, rows in [("sources", load), ("annual", annual)]:
    a = pd.DataFrame(rows)
    a.to_csv(here / f"{name}.csv", index=False, float_format="%.12g")
print(pd.DataFrame(load).query("case==@pick").round(2).to_string(index=False))
