"""Define a second pass along the training slow-flow mass constraint."""

import sys
from pathlib import Path

import pandas as pd
from route import name

work = Path(sys.argv[1])
d = pd.read_csv(work / "inputs.csv", index_col=0).loc["1982-01-01":"1985-12-31"]
slow = (d.event == 0) & (d.surface_m3 == 0)
for pa in [10, 19, 30, 40, 50]:
    a = pd.read_csv(work / "daily" / name(1, pa) / "routed/water_events.csv")
    a.index = pd.date_range("1980-01-01", periods=len(a)).strftime("%Y-%m-%d")
    target = d.obs_kg[slow].sum() / a.loc[d.index[slow], "outlet_sediment_kg"].sum()
    # Confirm the estimate with the full solver. Do not assume linear export.
    print(f"{target:.5g},{pa}")
