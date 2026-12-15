"""Attribute the fixed channel inputs to hills without changing a pass."""

import shlex
import sys
from pathlib import Path

import numpy as np
import pandas as pd

root, work = map(Path, sys.argv[1:])
d = pd.read_csv(work / "inputs.csv", index_col=0, parse_dates=["date"])
a = pd.read_csv(work / "bw.csv")
a["date"] = pd.to_datetime(a.year.astype(str) + a.j.astype(str).str.zfill(3), format="%Y%j")
records = []
for hill in range(1, 587):
    lines = [
        s
        for s in (root / f"runs/p{hill}.sol").read_text().splitlines()
        if s.strip() and not s.lstrip().startswith("#")
    ]
    slp = (root / f"runs/p{hill}.slp").read_text().splitlines()
    assert lines[0].strip() in ("9002", "7778") and slp[1].strip() == "1", (hill, lines[0], slp[1])
    area = float(slp[2].split()[1]) * float(slp[3].split()[1])
    fields, soil = (
        (shlex.split(lines[3]), shlex.split(lines[4]))
        if lines[0].strip() == "9002"
        else (["", "developed"], shlex.split(lines[3]))
    )
    records.append(
        {
            "hill": hill,
            "soil": soil[0],
            "cover": fields[1],
            "frost": int(lines[2].split()[1]),
            "version": int(lines[0]),
            "area_m2": area,
        }
    )
sites = pd.DataFrame(records).set_index("hill")
assert sites.index[sites.version == 7778].to_list() == [233, 372]
assert sites.frost.equals(sites.version.eq(7778).astype(int))
d["fit"] = (d.index.year >= 1982) & (d.index.year <= 1985)
d["test"] = (d.index.year >= 1986) & (d.index <= "1992-09-29")
rows = []
for period in ["fit", "test"]:
    z = d[d[period]]
    high = z[z.event > 0].groupby("event").obs_kg.sum().nlargest(2).index
    large = z.event.isin(high)
    for label, mask in [
        ("outside", z.event == 0),
        ("two largest", large),
        ("other events", (z.event > 0) & ~large),
    ]:
        dates = z.index[mask]
        subset = a[a.date.isin(dates)]
        by_hill = subset.groupby("hill").sediment.sum().reindex(sites.index, fill_value=0.0)
        sites[period + "_" + label.replace(" ", "_") + "_kg"] = by_hill
        np.testing.assert_allclose(z.hills_kg[mask].sum(), by_hill.sum(), rtol=1e-12)
        for key, ids in [
            ("all", sites.index),
            ("bare", sites[sites.cover == "bare"].index),
            ("volcanic", sites[sites.soil == "Rock outcrop, volcanic"].index),
            ("top five", by_hill.nlargest(5).index),
        ]:
            rows.append(
                {
                    "period": period,
                    "window": label,
                    "group": key,
                    "count": len(ids),
                    "area_m2": sites.loc[ids, "area_m2"].sum(),
                    "hills_kg": by_hill[ids].sum(),
                    "mass_share": by_hill[ids].sum() / by_hill.sum(),
                    "water_m3": subset[subset.hill.isin(ids)].water.sum(),
                }
            )
for name, frame in [
    ("supply", pd.DataFrame(rows)),
    ("hills", sites.sort_values("test_outside_kg", ascending=False).head(20).reset_index()),
]:
    frame.to_csv(work / "report" / f"{name}.csv", index=False, float_format="%.12g")
print(sites.groupby("cover").agg({"area_m2": ["size", "sum"], "test_outside_kg": "sum"}))
