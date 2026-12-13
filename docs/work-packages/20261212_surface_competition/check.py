"""Keep histories, dated stocks and paired source recoveries separate."""
from collections import defaultdict
import csv
from pathlib import Path
import sys

work = Path(sys.argv[1])
prior = Path(__file__).resolve().parent.parent / "20261212_surface_establishment"


def read(file):
    with file.open() as f:
        return list(csv.DictReader(f))


def verify(r):
    for k in ("surface_pct", "mineral_pct", "nonextract_pct"):
        assert 0 <= float(r[k]) <= 100
    assert abs(sum(float(r[k]) for k in ("surface_pct", "mineral_pct", "nonextract_pct"))-100) < 2e-6
    assert abs(sum(float(r[k]) for k in ("soil_live_pct", "active_pct", "fixed_pct"))
               - float(r["nonextract_pct"])) < 2e-6


obs = {(r["sample"], r["dose_mg_kg"]): float(r["mass_pct"])*float(r["final_n_pct"])/float(r["initial_n_pct"])
       for r in read(prior / "observations.csv")}
key = "sample dose oxidation fast_n lag priority".split()
control = {tuple(r[k] for k in key): r for r in read(work / "assay.csv")
           if r["day"] == "30" and r["access"] == "1"}
groups = defaultdict(dict)
params = "rate soil_first oxidation priority fast_n lag".split()
for r in read(work / "lab.csv"):
    verify(r)
    if r["rate"] == "0":
        previous = control[tuple(r[k] for k in key)]
        for old, new in (("live_fertilizer","live_fertilizer"), ("total_n_pct","straw_n_pct"),
                         ("respired_c","surface_resp_c")):
            assert abs(float(previous[old])-float(r[new])) < 1e-6
    groups[tuple(r[k] for k in params)][r["sample"],r["dose"]] = r
assert len(groups) == 720
with (work/"contrast.csv").open("w") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(params+"hits stem_change mix_change leaf_change low_leaf low_stem high_leaf high_stem".split())
    for config, records in groups.items():
        assert records.keys() == obs.keys()
        stocks = {key: float(r["straw_n_pct"]) for key,r in records.items()}
        changes = [stocks[k,"100"]-stocks[k,"10"] for k in ("stem","mix","leaf")]
        hits = sum(abs(stocks[k]/obs[k]-1)<=.5 for k in obs)
        ratios = []
        for dose in ("10","100"):
            def concentration(kind):
                r = records[kind,dose]
                return float(r["live_fertilizer"])/float(r["mass"])
            for kind in ("leaf","stem"):
                den = concentration(kind)
                ratios.append(concentration("mix")/den if den else None)
        out.writerow([*config,hits,*[f"{x:.5f}" if x is not None else "" for x in changes+ratios]])

cores = read(work/"core.csv")
assert len(cores) == 4320
for r in cores:
    verify(r)
    assert r["opening_n_pct"] == {"0.25":"203.87976","1":"106.70332"}[r["conditioning"]]
winter = read(work/"winter.csv")
assert len(winter) == 16
for r in winter:
    verify(r)
    assert abs(float(r["winter_n_pct"])-92.2058) < .0001
    if r["c_per_day"] == "0":
        assert abs(float(r["straw_n_pct"])-106.1049) < .0001

# Physical host already has a soil competitor. Count days with positive
# growth in both placements and verify the whole-profile immobilization.
def key(row):
    return tuple(int(row[k]) for k in ("ofe", "year", "julian_day"))


with (work/"overlap.csv").open("w") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow("case lag priority shared_days surface_n top_n shared_surface_n shared_top_n peak_year peak_jd peak_combined_n".split())
    for run in read(work/"history.csv"):
        case, lag, priority = run["case"], run["lag"], f'{float(run["priority"]):g}'
        folder = work / lag / priority / case
        surface = {key(r): float(r["immobilized_n"]) for r in read(folder/"surface.csv")}
        top = {}
        total = surface.copy()
        for r in read(folder/"carbon.csv"):
            uptake = float(r["growth_c"])/8
            total[key(r)] += uptake
            if r["layer"] == "1":
                top[key(r)] = uptake
        assert len(surface) == 1095 and top.keys() == surface.keys()
        for r in read(folder/"ledger.csv"):
            if r["species"] == "1":
                assert abs(float(r["immobilized"])-total[key(r)]) < 1e-10
        shared = [k for k in surface if surface[k] > 0 and top[k] > 0]
        peak = max(shared, key=lambda k: surface[k]+top[k])
        masses = [sum(pool[k] for k in days) for days in (surface, shared) for pool in (surface, top)]
        out.writerow([case,lag,priority,len(shared),*[f"{x:.6f}" for x in masses],
                      *peak[1:],f"{surface[peak]+top[peak]:.6f}"])


def positive(r):
    return (all(float(r[k] or 0)>1 for k in ("low_leaf","low_stem","high_leaf","high_stem"))
            and all(float(r[k])>0 for k in ("stem_change","mix_change","leaf_change")))


for rate in ("0","2","10","30","60","100"):
    lab = [r for r in read(work/"contrast.csv") if r["rate"] == rate]
    matched = [r for r in lab if positive(r)]
    day6 = [r for r in cores if r["day"] == "6" and r["rate"] == rate]
    counts = []
    for fixed in ("0","0.5"):
        cols = ("surface_pct", "mineral_pct", "nonextract_pct")
        counts.append(sum(r["fixed"] == fixed and all(0.5 <= float(r[k])/x <= 1.5
                          for k,x in zip(cols,(1.3,31.3,49.5))) for r in day6))
    print("C rate", rate, "directions",len(matched),"of",len(lab),
          "with six stock hits",sum(r["hits"]=="6" for r in matched),
          "core coverage by fixed fraction",counts)
