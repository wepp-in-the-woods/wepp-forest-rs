"""Recheck the eight historical hills and retain paired daily extrema."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "20261214_hillslope_balances")
)
import study

work = Path(sys.argv[1]).resolve()
with (study.ROOT / "inventory.csv").open() as f:
    inventory = dict(enumerate(study.csv.DictReader(f), 1))
out = []
for i in study.PANEL:
    row = inventory[i]
    base = work / str(i)
    for model in ("rs", "forest"):
        study.run(work, i, row, model)
    width, lengths = study.geometry(base / "rs")
    index = list(study.keys(*(int(row[k]) for k in ("first_year", "years", "ofes"))))
    dates = [(y, d) for o, y, d in index if o == len(lengths)]
    (nf, f), (nr, r) = [
        study.history(base / m, row, index, width, lengths) for m in ("forest", "rs")
    ]
    missing = np.count_nonzero((f["pass_runvol_m3"] > 0) != (r["pass_runvol_m3"] > 0))
    for qty in [
        "Q_mm",
        "pass_runvol_m3",
        "pass_det_kg",
        "pass_dep_kg",
        "pass_export_kg",
    ]:
        delta = r[qty] - f[qty]
        j = abs(delta).argmax()
        year, day = dates[j]
        out.append(
            {
                "hill": i,
                "ofe": len(lengths),
                "quantity": qty,
                "days": len(dates),
                "forest_events": nf["pass_events"],
                "rust_events": nr["pass_events"],
                "unmatched": missing,
                "forest": f[qty].sum(),
                "rust": r[qty].sum(),
                "year": year,
                "day": day,
                "forest_worst": f[qty][j],
                "rust_worst": r[qty][j],
                "delta_worst": delta[j],
            }
        )
pd.DataFrame(out).to_csv(work / "panel.csv", index=False, float_format="%.12g")
