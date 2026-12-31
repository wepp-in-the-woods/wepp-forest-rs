"""Verify denominator, release parity probe, accepted budgets and model evidence."""

import hashlib
import json
from pathlib import Path

import pandas as pd

from short import x, z

here = Path(__file__).resolve().parent
one = pd.read_csv(here / "times.csv")
years = pd.read_csv(here / "years.csv")
assert len(one) == 156 and one.status.eq(0).all()
assert (one.groupby(["geometry", "hill"]).model.nunique() == 13).all()
assert (
    len(years) == 56 and (years.groupby(["geometry", "hill"]).year.nunique() == 4).all()
)
assert years.max_annual_mm.max() < 5 and years.peak_shift_min.eq(0).all()
assert one.query("model=='bound'").max_annual_mm.max() < 5
assert one.query("model=='coarse'").max_annual_mm.max() > 5
assert one.query("model=='one'").max_annual_mm.max() > 5
assert len(pd.read_csv(here / "work.csv").groupby(["geometry", "hill"])) == 12
for name, expected in json.loads((here / "decks.json").read_bytes()).items():
    assert hashlib.sha256((x / name).read_bytes()).hexdigest() == expected
for arm in ["bound", "rate", "mid", "bis4", "bis6", "fast", "new2", "new4", "new6"]:
    sample = z / "runs" / arm / "g2/549/log"
    assert "target_m=2 " in sample.read_text().splitlines()[0]
print("156 first-year runs, 56 annual checks and original deck hashes verified")
