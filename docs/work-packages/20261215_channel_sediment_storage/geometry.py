"""Check implied bed volumes using the existing DCAP bulk density."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

deck, folder = (Path(x) for x in sys.argv[1:3])
lines = (deck / "runs/pw0.slp").read_text().splitlines()
data = pd.read_csv(folder / "reaches.csv")
reach = data.groupby(["element", "order", "area_m2"], as_index=False).sum(
    numeric_only=True
)
np.testing.assert_array_equal(reach.element, np.arange(587, 893))
reach["width_m"] = [float(lines[2 + 3 * i].split()[1]) for i in range(306)]
reach["length_m"] = [float(lines[3 + 3 * i].split()[1]) for i in range(306)]
reach["footprint_m2"] = reach.width_m * reach.length_m
density = 96 * 0.45359237 / 0.3048**3
reach["closing_kg"] = reach.closing_channel_kg + reach.closing_hill_kg
reach["equivalent_mm"] = 1000 * reach.closing_kg / (density * reach.footprint_m2)
assert np.isfinite(reach.equivalent_mm).all()
network = pd.read_csv(folder / "budgets.csv")
r = network.query("site=='black' and case=='mobile' and period=='history'").iloc[0]
for col, source in [
    ("closing_kg", r.closing_t),
    ("fresh_kg", r.det_t),
    ("local_hill_kg", r.hill_t),
]:
    np.testing.assert_allclose(reach[col].sum() / 1000, source, rtol=1e-10, atol=0.0)
keys = [
    "element",
    "order",
    "area_m2",
    "width_m",
    "length_m",
    "footprint_m2",
    "closing_kg",
    "closing_hill_kg",
    "closing_channel_kg",
    "equivalent_mm",
]
rank = reach[keys].sort_values("equivalent_mm", ascending=False)
rank.to_csv(folder / "footprint.csv", index=False, float_format="%.12g")
print(rank.head().to_string(index=False))
print(rank.equivalent_mm.describe())
print(
    "Overall mm", 1000 * reach.closing_kg.sum() / (density * reach.footprint_m2.sum())
)
