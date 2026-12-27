"""Cross-check the dated report against fresh full-precision scratch output."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

w = Path(sys.argv[1])
s = Path(__file__).resolve().parent
for path in sorted(s.glob("*.csv")):
    source = w / path.name
    if (w / (path.stem + "_summary.csv")).exists():
        source = w / (path.stem + "_summary.csv")

    def load(p):
        return pd.read_csv(p).drop(
            columns=["elapsed", "seconds", "wall_s", "cpu_s"], errors="ignore"
        )

    pd.testing.assert_frame_equal(load(source), load(path), check_exact=True)
    print(path.name, "matches")
paired = pd.read_csv(w / "recheck/regroup.csv")
assert len(paired) == 28 and (paired.iloc[:, 3:7].abs() <= 0.1).all().all()
layers = []
for n in (80, 160):
    panel = np.load(w / f"series{n}.npz")
    # Independent outlet depth per layer over the full plane.
    layers.append(panel["side"][: 31 * 24, -1, :] * 1000 / n)
d = layers[1] - layers[0]
passed = np.flatnonzero(abs(d.sum(1).cumsum()) >= 0.1)
assert passed[0] == 19 * 24 + 9
for day in (20, 29):
    a = d[(day - 1) * 24 : day * 24].sum(axis=0)
    print("December", day, "terminal differences by depth", a)
    assert round(a[2], 4) == round(a.sum(), 4)  # precision of the reported increments
p = pd.read_csv(w / "bands.csv")
for (first, last), group in p.groupby(["start", "end"]):
    total = group[group.to - group.x == 80].iloc[0, 4:].to_numpy(dtype=float)
    for size in [20, 1]:
        rows = group[group.to - group.x == size]
        if len(rows):
            assert len(rows) == 80 // size
            cols = rows.iloc[:, 4:]
            # Tables retain ten significant digits. Include rounding of
            # every contribution as well as arithmetic in the cancellation.
            bound = (
                5e-10 * (abs(total) + cols.abs().sum(axis=0))
                + 80 * 1000 * np.finfo(float).eps
            )
            assert (abs(cols.sum(axis=0) - total) <= bound).all(), (first, last, size)
print("all bands reconcile")
