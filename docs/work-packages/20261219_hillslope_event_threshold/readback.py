"""Compare native threshold replays with exact hillslope delivery (Python + Arrow)."""
import argparse
import csv
import hashlib
import math
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def relative_loss_percent(exact, trial):
    positive = exact > 0
    return 100 * (exact[positive] - trial[positive]) / exact[positive]


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("root", type=Path)
parser.add_argument("original", type=Path, help="previous exact native run directory")
args = parser.parse_args()
file = "sediment_delivery.hill.parquet"
exact_dir = args.root / "result-0"
out = Path("output/interchange")
original = pq.read_table(args.original / out / file)
exact = pq.read_table(exact_dir / out / file)
assert exact.equals(original, check_metadata=False)
exact_kg = np.array(exact["outlet_delivery_kg"])
hill_ids = np.asarray(exact["wepp_id"])
exact_hills = np.bincount(hill_ids, weights=exact_kg)
previous = None
for cutoff in [0, 10, 100]:
    case = args.root / f"result-{cutoff}"
    assert digest(case / "stderr") == digest(args.original / "stderr")
    assert {p.name for p in (case/out).iterdir()} == {p.name for p in (args.original/out).iterdir()}
    for old in (args.original/out).iterdir():
        if old.name != file:
            assert digest(old) == digest(case / out / old.name), old
    table = pq.read_table(case / out / file)
    assert table.schema.metadata[b"hillslope_event_threshold_kg"] == str(cutoff).encode()
    for name in ["year", "wepp_id", "gross_detachment_kg", "hillslope_export_kg"]:
        assert table[name].equals(exact[name])
    kg = np.array(table["outlet_delivery_kg"])
    assert (kg >= 0).all() and (kg <= exact_kg).all()
    if previous is not None:
        assert (kg <= previous).all()
    previous = kg
    for name, den in [("channel_delivery_ratio","hillslope_export_kg"),
                      ("hillslope_to_outlet_sdr","gross_detachment_kg")]:
        divisor = np.asarray(table[den])
        live = divisor > 0
        np.testing.assert_array_equal(table[name].is_valid(), live)
        np.testing.assert_array_equal(np.asarray(table[name])[live], kg[live]/divisor[live])
    error = relative_loss_percent(exact_kg, kg)
    substantial = exact_kg >= 100
    error_over_100 = relative_loss_percent(exact_kg[substantial], kg[substantial])
    trial_hills = np.bincount(hill_ids, weights=kg)
    hill_error = relative_loss_percent(exact_hills, trial_hills)
    print(cutoff, "delivered", math.fsum(kg), "omitted", math.fsum(exact_kg-kg),
          "positive hill-years", len(error), "now zero", np.count_nonzero((kg == 0) & (exact_kg > 0)),
          "hill-year rel loss p50,p90,p95,p99,max", np.percentile(error,[50,90,95,99,100]),
          "whole-history hill rel loss p50,p90,p95,p99,max",np.percentile(hill_error,[50,90,95,99,100]),
          "hill-year exact delivery >=100 kg count,p95 relative loss",len(error_over_100),np.percentile(error_over_100,95),
          "max hill-year kg lost", max(exact_kg-kg),
          "whole-history positive hills",len(hill_error),"hills losing all delivery",np.count_nonzero((exact_hills > 0) & (trial_hills == 0)),
          "hill-years losing >10 percent", np.count_nonzero(error > 10))
with (args.root/"events.csv").open() as stream:
    rows = list(csv.DictReader(stream))
assert len(rows) == 1740
for label in ["positive","below10","below100"]:
    print(label, "events", sum(int(r[label+"_events"]) for r in rows),
          "mass kg",math.fsum(float(r[label+"_kg"]) for r in rows))
