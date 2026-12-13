"""Verify source accounting against earlier untagged results and score dose contrasts."""
import csv
from itertools import product
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
prior = here.parent / "20261212_surface_retention"
work = Path(sys.argv[1])


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


observed = {(r["sample"], r["dose_mg_kg"]): r for r in rows(here / "observations.csv")}
old = {(r["sample"], r["access"], r["fast_n"]): r for r in rows(prior / "assay.csv")
       if r["day"] == "30" and r["retain"] == "false"}
history = rows(work / "history.csv")
assert len(history) == 8
for row in rows(prior / "history.csv"):
    if row["variant"] == "base":
        current, = [r for r in history if r["case"] == row["case"] and r["lag"] == "0"]
        for key in ("harvest", "uptake", "surface_immobilized"):
            assert current[key] == row[key]

samples = rows(work / "assay.csv")
idx = {(r["sample"], r["dose"], r["form"], r["access"], r["fast_n"], r["lag"], r["day"]): r
       for r in samples}
assert len(idx) == len(samples) == 576
for (sample, dose, form, access, fast, lag, day), r in idx.items():
    if lag == "0" and day == "30":
        ref = old[sample + dose, access, fast]
        assert abs(float(r["total_n_pct"]) - float(ref["total_n_pct"])) < .00006
    if sample != "stem":
        base = idx[sample, dose, form, access, fast, "0", day]
        assert all(r[k] == base[k] for k in r if k != "lag")
    assert abs(float(r["live_soil"]) - float(r["live_native"]) - float(r["live_fertilizer"])) < .000002

# Unknown label dilution cancels in a within-dose, common-enrichment ratio.
# Check both possible dry-mass denominators for the tracer flux.
with (work / "scores.csv").open("w") as out:
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow("form access fast_n lag n_hits stem_response mix_response leaf_response low_mix_leaf high_mix_leaf high_mix_leaf_initial".split())
    for form, access, fast, lag in product(("nh4", "no3"), ("1", "0.01"), ("0.71", "0.39"), ("0", "7", "14", "28")):
        scores = {}
        hits = 0
        for (sample, dose), obs in observed.items():
            r = idx[sample, dose, form, access, fast, lag, "30"]
            target = float(obs["mass_pct"]) * float(obs["final_n_pct"]) / float(obs["initial_n_pct"])
            hits += abs(float(r["total_n_pct"]) / target - 1) <= .5
            scores[sample, dose] = r
        changes = [float(scores[s, "100"]["total_n_pct"]) - float(scores[s, "10"]["total_n_pct"])
                   for s in ("stem", "mix", "leaf")]
        ratios = []
        for dose in ("10", "100"):
            a, b = scores["mix", dose], scores["leaf", dose]
            initial = float(a["live_fertilizer"]) / float(b["live_fertilizer"])
            ratios.append(initial * float(b["mass_pct"]) / float(a["mass_pct"]))
        writer.writerow([form, access, fast, lag, hits, *[f"{v:.4f}" for v in (*changes, *ratios, initial)]])
