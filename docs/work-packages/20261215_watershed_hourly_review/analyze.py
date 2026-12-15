"""Summarize HBP, Blackwood route controls and diagnostic replay in scratch."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
pkg = Path(__file__).resolve().parent
for case in ("m4", "road_route", "bw"):
    a = pd.read_csv(root / f"{case}.csv")
    dry = pd.read_csv(root / f"{case}.none", header=None)
    wet = a[a.sediment > 0]
    print(case, "hills, events, positive, multi-hour, peak hour differs",
          len(dry), len(a), len(wet), (wet.dirty > 1).sum(), (wet.peakq != wet.peaks).sum())
    print("kg total, multi-hour, redistributed", a.sediment.sum(),
          wet[wet.dirty > 1].sediment.sum(), a.shift_kg.sum())
    print("m3 surface, lateral+tile, base", a.water.sum(), a.slow.sum() + dry[1].sum(),
          a.base.sum() + dry[2].sum())
    print("max abs discrepancies m3, kg (concentrations), kg (gross)",
          *a[["v_error", "kg_error", "gross_error"]].abs().max())

bw = root / "bw"
top = {}
for i, line in enumerate((bw / "runs/pw0.str").read_text().splitlines()[1:], 587):
    for slot, x in enumerate(line.split()[1:4]):
        if int(x):
            top[int(x)] = (i, slot == 2)
assert len(top) == 586
a["element"] = a.hill.map(lambda i: top[i][0])
print("top hills and kg", sum(v[1] for v in top.values()),
      a[a.hill.map(lambda i: top[i][1])].sediment.sum())
keys = ["element", "year", "j"]
counts = a.groupby(keys).size()
slots = pd.Series([v[0] for v in top.values()]).value_counts()
print("partial local event days", (counts < counts.index.get_level_values(0).map(slots)).sum())
print("diameter sets, mixed days, mixed with both positive", a.diam.nunique(),
      (a.groupby(keys).diam.nunique() > 1).sum(),
      (a[a.sediment > 0].groupby(keys).diam.nunique() > 1).sum())
assert a.query("year == 1987 and j == 121").empty

dates = pd.date_range("1980-01-01", "1992-12-31")
events = pd.read_csv(pkg.parent / "20261214_blackwood_sediment/events.csv")
e = events.query("flow == 'rock25' and pa == 19 and period == 'test'")[["start", "end", "obs_kg"]].copy()
assert len(e) == 17
outlets = []
for name in ("point", "average"):
    x = pd.read_csv(bw / name / "water_events.csv")
    assert (x.element == 892).all() and np.all(dates.year == x.year) and np.all(dates.dayofyear == x.day)
    x.index = dates
    outlets.append(x)
    y = x.outlet_sediment_kg
    e[name + "_kg"] = [y.loc[i.start:i.end].sum() for i in e.itertuples()]
    print(name, "within 50%", (e[name + "_kg"] / e.obs_kg).between(.5, 1.5).sum())
    print("period m3, kg", x.volume_m3.sum(), y.sum())
print("windows kg", *e.iloc[:, 2:].sum())
print("largest two kg", *e.nlargest(2, "obs_kg").iloc[:, 2:].sum())
e.to_csv(root / "windows.csv", index=False, float_format="%.12g")
p, b = outlets
for col in ["volume_m3", "peak_m3_s", "outlet_sediment_kg"]:
    k = (p[col] - b[col]).abs().idxmax()
    print(col, "largest change", k.date(), p.loc[k, col], b.loc[k, col])

cols = "kind year day element volume peak incoming det dep export exposure cmin rawmin balance surface slow loss"
d = pd.read_csv(bw / "diag", names=cols.split()).sort_values(["year", "day", "element"])
assert d.kind.eq("diag").all() and np.isfinite(d.iloc[:, 1:]).all().all()
assert len(d) == len(dates) * 306 and not d.duplicated(["year", "day", "element"]).any()
assert d.groupby(["year", "day"]).element.nunique().eq(306).all()
assert np.allclose(d[d.element == 892].export, p.outlet_sediment_kg)
for label, f in [("network", d), ("outlet", d[d.element == 892]),
                 ("1987/121", d.query("year == 1987 and day == 121"))]:
    long = f.loc[(f.exposure > 86400) & (f.det > 0)]
    print(label, "total, detaching, exposure > day, det kg, det kg on long days",
          len(f), (f.det > 0).sum(), len(long), f.det.sum(), long.det.sum())
    print("positive volume, negative coefficient among positive, negative raw outlet",
          (f.volume > 0).sum(), ((f.volume > 0) & (f.cmin < 0)).sum(), (f.rawmin < 0).sum())
    print("longest", *f.loc[f.exposure.idxmax(), cols.split()[1:11]])
print("1987/121 outlet kg", p.loc["1987-05-01", "outlet_sediment_kg"])
dry_load = d.loc[((d.volume <= .001) | (d.peak <= 0)) & (d.incoming > 0)]
print("incoming sediment under dry guard count, kg", len(dry_load), dry_load.incoming.sum())
