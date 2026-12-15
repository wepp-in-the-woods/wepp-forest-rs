"""Show erosion timesteps separately from surface travel on Hill 60 and the ensemble."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.ticker import StrMethodFormatter

out = Path(sys.argv[1]) / "report"
h = pd.read_csv(out / "hours.csv").query("id==60")
d = h[h.run == "hours"]
r = h[h.run == "both"]
cases = pd.read_csv(out / "histories.csv").groupby("arm").sed_kg_m.sum()
ref = pd.read_csv(
    Path(__file__).resolve().parent.parent
    / "20261214_hourly_runoff_trial/histories.csv"
)
october = ref.loc[ref.model == "261010", "sed_kg_m"].sum()
ink = "#173248"
teal = "#047973"
purple = "#714894"
orange = "#ba5027"
gray = "#567085"
plt.rcParams.update(
    {
        "font.size": 10,
        "text.color": ink,
        "axes.labelcolor": ink,
        "axes.spines.top": False,
        "axes.spines.left": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#bbcdd2",
        "xtick.color": gray,
        "ytick.color": gray,
    }
)
fig = plt.figure(figsize=(12.2, 6.4))
fig.text(
    0.045, 0.927, "How much erosion does one peak represent?", weight="bold", size=20
)
fig.text(
    0.045,
    0.87,
    "Disturbed hillslopes   /   60 soil and management profiles   /   2000–2099 McKenzie climate",
    color=gray,
    size=11,
)
a = fig.add_axes([0.083, 0.50, 0.36, 0.235])
b = fig.add_axes([0.083, 0.19, 0.36, 0.225])
c = fig.add_axes([0.653, 0.225, 0.288, 0.51])
a.set_title("Hill 60   ·   April 12, 2065", loc="left", size=12, pad=13, weight="bold")
a.bar(d.hour, d.flow_mm, width=0.76, color=teal, label="Soil return")
a.plot(r.hour, r.flow_mm, "o-", color=purple, ms=3, lw=1.9, label="After travel")
a.legend(frameon=False, fontsize=9, loc="upper right")
a.set(ylabel="Runoff (mm)", ylim=(0, 21))
b.bar(d.hour, d.sed_kg_m, width=0.76, color=teal)
b.plot(r.hour, r.sed_kg_m, "o-", color=purple, ms=3, lw=1.9)
b.set(ylabel="Delivery (kg/m)", xlabel="Model hour", ylim=(0, 7.6))
b.text(7.1, 5.7, "8 of 13 wet hours\nexported sediment", size=10, weight="bold")
for x in [a, b]:
    x.set(xlim=(0.4, 14.6), xticks=range(1, 15))
    x.set_axisbelow(True)
    x.grid(axis="y", color="#dde6ea")
    x.tick_params(length=0, pad=4)
labels = [
    "One peak",
    "One peak\n+ travel",
    "Hourly erosion",
    "Hourly erosion\n+ travel",
    "261010",
]
values = [cases.day, cases.travel, cases.byhour, cases.both, october]
y = np.array([4, 3, 2, 1, -0.25])
c.barh(y, values, color=[orange, orange, teal, purple, gray], height=0.58)
for level, v in zip(y, values, strict=True):
    c.text(
        v + 2600, level, f"{v:,.0f}", ha="left", va="center", weight="bold", size=9.5
    )
c.set(
    yticks=y,
    yticklabels=labels,
    xlim=(0, 160000),
    xticks=[0, 50000, 100000, 150000],
    xlabel="Sum of delivery across profiles (kg/m)",
)
c.set_title(
    "All 60 profiles   ·   Full histories", loc="left", size=12, pad=13, weight="bold"
)
c.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
c.set_axisbelow(True)
c.grid(axis="x", color="#dde6ea")
c.tick_params(length=0, pad=6)
fig.text(
    0.045,
    0.048,
    "Travel routes saturation return across the hillslope. All four Rust runs retain the combined hourly runoff peak. The October release is a reference.",
    size=9.5,
    color=gray,
)
fig.savefig(out / "sediment.png", dpi=165)
