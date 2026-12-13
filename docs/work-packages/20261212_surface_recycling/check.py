"""Check controls, conservation, and treatment contrasts against the previous assay."""
import csv
from collections import defaultdict
from itertools import product
from pathlib import Path
import sys

prior = Path(__file__).resolve().parent.parent / "20261212_surface_establishment"
work = Path(sys.argv[1])


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


obs = {(r["sample"], r["dose_mg_kg"]): r
       for r in rows(prior / "observations.csv")}
old = {(r["sample"], r["dose"], r["access"], r["fast_n"], r["lag"], r["day"]): r
       for r in rows(prior / "assay.csv") if r["form"] == "nh4"}
data = rows(work / "assay.csv")
fields = "sample dose oxidation access fast_n lag priority day".split()
idx = {tuple(r[k] for k in fields): r for r in data}
assert len(idx) == len(data) == 5400
for (sample, dose, ox, access, fast, lag, priority, day), r in idx.items():
    baseline = idx[sample, dose, "0", access, fast, lag, "0", day]
    # Changing donors alone must leave growth and respiration unchanged.
    for key in ("total_n_pct", "respired_c"):
        assert abs(float(r[key]) - float(baseline[key])) < 2e-6
    if priority == ox == "0" and fast in ("0.71", "0.39"):
        baseline = old[sample, dose, access, fast, lag, day]
        assert all(r[k] == baseline[k] for k in baseline if k != "form")
    assert abs(float(r["live_soil"]) - float(r["live_native"]) - float(r["live_fertilizer"])) < 2e-6

history = rows(work / "history.csv")
assert len(history) == 12
for r in history:
    if float(r["priority"]) == 0:
        ref, = [v for v in rows(prior / "history.csv")
                if v["case"] == r["case"] and v["lag"] == r["lag"]]
        for k in ("harvest", "uptake", "surface_immobilized", "surface_respired_c"):
            assert r[k] == ref[k]


def ratios(records, field, initial=False):
    for dose in ("10", "100"):
        def concentration(kind):
            row = records[kind, dose]
            value = float(row[field])
            return value if initial else value / float(row["mass_pct"])
        for kind in ("leaf", "stem"):
            yield concentration("mix") / concentration(kind)


print("Observed mixture/leaf and mixture/stem at low then high dose",
      list(ratios(obs, "flux_ug_g_day", True)))
with (work / "scores.csv").open("w") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(("oxidation access fast_n lag priority n_hits stem_response mix_response leaf_response "
                     "low_mix_leaf low_mix_stem high_mix_leaf high_mix_stem "
                     "initial_low_mix_leaf initial_low_mix_stem initial_high_mix_leaf initial_high_mix_stem").split())
    for params in product(("0", "0.1", "1"), ("1", "0.01"), ("0.71", "0.67", "0.63", "0.55", "0.39"),
                          ("0", "14"), ("0", "0.25", "0.5", "0.75", "1")):
        records = {}
        hits = 0
        for (sample, dose), measured in obs.items():
            r = idx[sample, dose, *params, "30"]
            target = float(measured["mass_pct"]) * float(measured["final_n_pct"]) / float(measured["initial_n_pct"])
            hits += abs(float(r["total_n_pct"]) / target - 1) <= .5
            records[sample, dose] = r
        change = [float(records[kind, "100"]["total_n_pct"]) - float(records[kind, "10"]["total_n_pct"])
                  for kind in ("stem", "mix", "leaf")]
        values = [*change, *ratios(records, "live_fertilizer"), *ratios(records, "live_fertilizer", True)]
        writer.writerow([*params, hits, *[f"{v:.4f}" for v in values]])

# Recombine existing, independent treatments to test whether the assumption
# of a common fast N share alone rules out the low-dose contrast.
groups = defaultdict(dict)
for (sample, dose, ox, access, fast, lag, priority, day), row in idx.items():
    if day == "30":
        groups[ox, access, lag, priority][sample, fast, dose] = row
for separate in (False, True):
    possible = []
    for group in groups.values():
        for mix, leaf in product(("0.71", "0.67", "0.63", "0.55", "0.39"), repeat=2):
            if not separate and mix != leaf:
                continue
            if any(float(group[name, f, "100"]["total_n_pct"]) <= float(group[name, f, "10"]["total_n_pct"])
                   for name, f in (("mix", mix), ("leaf", leaf))):
                continue
            a, b = group["mix", mix, "10"], group["leaf", leaf, "10"]
            initial = float(a["live_fertilizer"]) / float(b["live_fertilizer"])
            possible.append((initial * float(b["mass_pct"]) / float(a["mass_pct"]), initial))
    print("Separate fast shares allowed", separate, "largest low-dose mixture/leaf ratios",
          max(a for a, _ in possible), max(b for _, b in possible))
