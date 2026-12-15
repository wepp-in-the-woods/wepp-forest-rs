"""Calibrate hourly K at the original shear and transfer both daily picks."""

import sys
from pathlib import Path

import pandas as pd
from route import name

work = Path(sys.argv[1])
days = pd.read_csv(work / "inputs.csv", index_col=0, parse_dates=["date"]).loc["1982":"1985"]
ref = pd.read_csv(work / "hourly" / name(1, 19) / "routed/sediment_budget.csv")
ref.index = pd.date_range("1980-01-01", "1992-12-31")
slow = days[(days.event == 0) & (days.surface_m3 == 0)]
ratio = slow.obs_kg.sum() / ref.loc[slow.index, "outlet_kg"].sum()
picks = (work / "daily_selection.txt").read_text().splitlines()
for pick in picks:
    print(pick[1:].replace("_s", ","))
print(f"{ratio:.5g},19")
