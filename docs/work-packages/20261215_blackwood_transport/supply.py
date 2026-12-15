"""Check for depletion with elapsed time using identical calendar years."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from run import CAL

work = Path(sys.argv[1])
dates = pd.date_range("1980-01-01", "1992-12-31")
m = pd.read_csv(CAL / "armoring_coefficients.csv")
rows = []
for name in ["reference", "depth400", "depth40", "depth4", "renew400"]:
    a = np.memmap(
        work / (name + ".bin"), dtype="<f8", mode="r", shape=(len(dates), len(m), 21)
    )
    for year in dates.year.unique():
        sub = a[dates.year == year]
        det = sub[:, :, 6].sum(axis=0)
        rows.append(
            {
                "case": name,
                "year": year,
                "outlet_m3": sub[:, -1, 3].sum(),
                "outlet_kg": sub[:, -1, 8].sum(),
                "det_kg": det.sum(),
                "active_reaches": (det > 0).sum(),
                **{
                    f"order{i}_kg": det[m.strahler_order == i].sum()
                    for i in range(1, 5)
                },
            }
        )
df = pd.DataFrame(rows)
df.to_csv(work / "report/annual.csv", index=False, float_format="%.12g")
print(df.pivot(index="year", columns="case", values="det_kg").div(1000).round(2))
print(df.pivot(index="year", columns="case", values="active_reaches"))
