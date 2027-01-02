"""Join each original report to the two controlled replays, preserving shared cases."""

import sys
from pathlib import Path

import pandas as pd

root = Path(sys.argv[1])
study = Path(__file__).resolve().parents[1]
totals = pd.read_csv(root / "totals.csv").set_index(["case", "mode"])
cols = ["outlet_m3", "gain_kg", "loss_kg", "outlet_kg"]
records = []
for i in range(1, 5):
    original = pd.read_csv(study / f"i{i}/totals.csv")
    original = (
        original[original.schedule == "production"]
        .rename(columns={"water_m3": "outlet_m3"})
        .set_index("case")
    )
    for case, r in original.iterrows():
        row = {
            "stage": f"I{i}",
            "case": case,
            "revision": "5c75d64c" if i == 4 else "1872d074",
        }
        for key in cols:
            a, b = [totals.loc[(case, mode), key] for mode in ("legacy", "corrected")]
            for label, value in [
                ("archive", r[key]),
                ("legacy", a),
                ("corrected", b),
                ("porosity_delta", b - a),
                ("from_archive", b - r[key]),
            ]:
                row[label + "_" + key] = value
        records.append(row)
frame = pd.DataFrame(records)
assert len(set(frame.case)) == 700
assert not frame.duplicated(["case", "stage"]).any()
assert (
    abs(
        frame.loc[frame.stage == "I4", [f"archive_{k}" for k in cols]].to_numpy()
        - frame.loc[frame.stage == "I4", [f"legacy_{k}" for k in cols]].to_numpy()
    ).max()
    < 1e-8
)
frame.to_csv(root / "comparisons.csv", index=False)
