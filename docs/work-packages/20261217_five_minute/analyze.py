"""Compare matched events. Depth in mm, peak in mm/h, loads in kg/m and interrill in kg/m²."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd

work = Path(sys.argv[1])
pkg = Path(__file__).resolve().parent
archive = pd.read_csv(pkg.parents[2] / "diagnostics/hillslopes/inventory.csv")
names = "year j source runoff direct returned p60 m60 calls60 det60 dep60 inter60".split()
modes = ["flat", "15", "5", "1", "selective", "rectangle", "mean_rain"]
for mode in modes:
    names.extend(k + mode for k in ["p", "m", "det", "dep", "inter", "calls"])
names.extend("wave60 wave5 wave1 storage wave5_fine water_err mass_err supply_err".split())
days, bins, histories = [], [], []
example_wave = {}
for log in sorted(work.glob("[0-9]*/probe.log"), key=lambda p: int(p.parent.name)):
    i = int(log.parent.name)
    row = archive.iloc[i-1]
    daily = pd.read_csv(log.with_name("base.csv"), float_precision="round_trip")
    assert daily.ofe.eq(1).all() and daily.simulation_year.max() == row.years
    daily["year"] = row.first_year + daily.simulation_year - 1
    wet = daily.loc[daily.runoff_mm > 0].set_index(["year", "julian_day"])
    seen = set()
    for line in log.read_text().splitlines():
        tag, *fields = line.split(",")
        if tag == "WAVE":
            if i == 1487 and fields[:2] == ["2079","197"]:
                example_wave[int(fields[2])] = float(fields[3])
            continue
        if tag == "BIN":
            bins.append([i, *map(float, fields)])
            continue
        assert tag == "DAY" and len(fields) in (8, len(names))
        key = (int(fields[0]), int(fields[1]))
        assert key not in seen
        seen.add(key)
        assert wet.at[key, "sed_leave_kg_m"] == float(fields[7])
        days.append([i, *key, fields[2], *map(lambda x: float(x) if x else np.nan, fields[3:])])
    assert seen == set(wet.index)
    histories.append(dict(id=i, run=row.run, days=len(daily), wet=len(wet), mm=daily.runoff_mm.sum(),
                          m60=daily.sed_leave_kg_m.sum(), peak60=daily.peak_mm_h.max()))
df = pd.DataFrame(days, columns=["id", *names])
x = df[df.m5.notna()].copy()
b = pd.DataFrame(bins, columns="id year j start_min rain_mm direct_mm return_mm peak_mm_h kg_m".split())
keys = ["id", "year", "j"]
sums = b.groupby(keys).agg(m5=("kg_m","sum"), p5=("peak_mm_h","max"))
assert len(sums) == len(x)
for col in ["m5","p5"]:
    check = x.set_index(keys)[col]
    print("Bin reconstruction", col, abs(sums[col]-check).max())
for mode in ["60", *modes]:
    assert (x["m"+mode] >= 0).all()
    print(mode, "sediment closure", abs(x["det"+mode]-x["dep"+mode]-x["m"+mode]).max())
for h in histories:
    g = x[x.id == h["id"]]
    f = df[df.id == h["id"]]
    h.update(refined=len(g), m5=h["m60"] + (g.m5-g.m60).sum(),
             peak5=f.p5.fillna(f.p60).max())
    for var in ["p","m"]:
        if len(g):
            r = g.loc[(g[var+"5"]-g[var+"60"]).abs().idxmax()]
            for k in ["year","j",var+"60",var+"5"]:
                h[var+"_maxdiff_"+k]=r[k]
hist = pd.DataFrame(histories)
print(hist[["days","wet","mm","m60","m5"]].sum())
print(df.groupby("source").m60.agg(["size","sum"]))
print(x[["water_err","mass_err","supply_err"]].max())
print(x.groupby("id")[["m60","m5","m1"]].sum())
groups = []
for source, g in [("direct",x[x.source=="direct"]),("mixed",x[x.source=="mixed"]),("all",x)]:
    for mode in ["60", *modes]:
        pk,m = g["p"+mode],g["m"+mode]
        groups.append(dict(source=source, days=len(g), method=mode, calls=int(g["calls"+mode].sum()),
                           median_peak_ratio=(pk/g.p60).median(), export=m.sum(),
                           abs_diff_vs_5=(m-g.m5).abs().sum(), max_diff_vs_5=(m-g.m5).abs().max(),
                           abs_diff_vs_1=(m-g.m1).abs().sum(), interrill=g["inter"+mode].sum()))
    print(source, "peak 1/5", (g.p1/g.p5).median(), "flat error", abs(g.mflat-g.m60).max())
summary=pd.DataFrame(groups)
print(summary.to_string(index=False))
d=x[x.source=="direct"]
print("Routed", (d.wave5/d.p5).median(), (d.wave5/d.wave60).median(), (d.wave5<d.p60).sum(),
      d.storage.sum(), d.direct.sum(), abs(d.wave5-d.wave5_fine).sum()/d.wave5_fine.sum())
print("largest selective peak delta", abs(x.pselective-x.p5).max())
print("Largest daily differences")
for a,c in [("p60","p5"),("m60","m5"),("m5","m1"),("m5","mrectangle")]:
    r=x.loc[(x[a]-x[c]).abs().idxmax()]
    print(a,c,r[keys+["runoff",a,c]].to_dict())
print(x.query("id==1487 and year==2079 and j==197").T)
out = work/"results"
out.mkdir(exist_ok=True)
event = b.query("id==1487 and year==2079 and j==197").set_index("start_min")
event = event.reindex(range(0, 1440, 5))
event[["id","year","j"]] = [1487,2079,197]
event["wave_mm_h"] = pd.Series(example_wave)
event = event.reset_index()
assert len(example_wave)==288
for table,name in [(hist,"histories"),(x,"events"),(summary,"methods"),
                   (event,"p4")]:
    table.to_csv(out/(name+".csv"), index=False, float_format="%.12g")
