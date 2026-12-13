"""Check experiment identities and report matched treatment responses."""
import csv
from pathlib import Path
import sys

here = Path(__file__).resolve().parent
prior = here.parent / "20261212_surface_field"
work = Path(sys.argv[1])


def rows(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


history = rows(work / "history.csv")
assert len(history) == 16
for old in rows(prior / "history.csv"):
    if old["variant"] not in ("full", "ten_pct"):
        continue
    variant = "base" if old["variant"] == "full" else "tenth"
    row, = [s for s in history if s["case"] == old["case"] and s["variant"] == variant]
    assert row["harvest"] == old["harvest_total"]
    assert row["uptake"] == old["uptake_total"]
    assert row["surface_immobilized"] == old["surface_uptake"]

assays = rows(work / "assay.csv")
lookup = {(r["sample"], r["activity"], r["access"], r["fast_n"], r["day"], r["retain"]): r
          for r in assays}
assert len(lookup) == len(assays) == 252
for record in rows(prior / "field.csv"):
    if record["opening_mineral_per_initial_n"] == record["spring_input_per_initial_n"] == "0":
        continue
    name = "winter" if record["spring_input_per_initial_n"] == "1" else "constant"
    current = lookup[name, record["activity"], "1", "0.71", record["day"], "false"]
    assert current["total_n_pct"] == record["live_inclusive_n"]
for key, row in lookup.items():
    plain = lookup[(*key[:-1], "false")]
    for field in ("net_soil_draw_pct", "loose_n_pct", "live_n_pct"):
        assert plain[field] == row[field]
    assert abs(float(row["total_n_pct"]) - float(row["dead_n_pct"])
               - float(plain["total_n_pct"])) < 0.00011

for access in ("1", "0.1", "0.01"):
    for retain in ("false", "true"):
        for fast in ("0.71", "0.39"):
            hits = 0
            treatment = []
            for kind in ("stem", "mix", "leaf"):
                pair = [lookup[kind + dose, "1", access, fast, "30", retain] for dose in ("10", "100")]
                hits += sum(abs(float(r["total_n_pct"]) / float(r["observed_n_pct"]) - 1) <= .5
                            for r in pair)
                treatment.append(round(float(pair[1]["total_n_pct"]) - float(pair[0]["total_n_pct"]), 2))
            print(access, retain, fast, hits, "of 6, high minus low", treatment)
