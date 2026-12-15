"""Plot Blackwood event performance, bed retention and source ambiguity."""

import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import StrMethodFormatter

folder = Path(sys.argv[1])


def table(name):
    d = pd.read_csv(folder / (name + ".csv"))
    return d[d.site == "black"]


events = table("events")
classes = table("classes")
budgets = table("budgets")
history = budgets[budgets.period == "history"].set_index("case")
fig = plt.figure(figsize=(12.5, 8.4), facecolor="white")
grid = fig.add_gridspec(
    2,
    2,
    height_ratios=[1.18, 1],
    left=0.089,
    right=0.966,
    bottom=0.107,
    top=0.85,
    hspace=0.64,
    wspace=0.29,
)
ax = fig.add_subplot(grid[0, :])
ink = "#122e40"
teal = "#007d78"
orange = "#ba501b"
blue = "#3467a8"
gray = "#657687"
fig.text(
    0.088,
    0.946,
    "Blackwood Creek  /  Sediment storage",
    weight="bold",
    color=ink,
    fontsize=20,
)
fig.text(
    0.089,
    0.907,
    "Combined discharge and hillslope inputs held fixed   •   Gauge measures suspended sediment, model reports total export",
    color=gray,
    fontsize=11,
)
ax.axhspan(0.5, 1.5, color="#e4f2eb")
ax.axhline(1, c="#8b948d", lw=0.8)
x = np.arange(17)
g = events[events.group == "gauge"]
for case, label, color, offset, symbol in [
    ("daily", "Daily", ink, -0.21, "o"),
    ("hourly", "Hourly", blue, -0.07, "s"),
    ("mobile", "Storage", orange, 0.07, "D"),
    ("classes", "Class budgets", teal, 0.21, "^"),
]:
    d = g[g.case == case]
    if d.empty:
        continue
    ax.scatter(
        x + offset,
        d.sim_t / d.gauge_t,
        c=color,
        label=label,
        s=34,
        marker=symbol,
        zorder=3,
    )
ax.set_yscale("log")
ax.set_xticks(x, pd.to_datetime(d.start).dt.strftime("%b %d\n%Y"), fontsize=8)
ax.set_ylabel("Simulated / measured")
ax.set_yticks(
    [0.01, 0.05, 0.1, 0.5, 1.0, 1.5, 3.0],
    ["0.01", "0.05", "0.1", "0.5", "1", "1.5", "3"],
)
ax.set_ylim(0.007, 4.0)
ax.set_xlim(-0.6, 16.6)
ax.set_title("Later observed events", loc="left", fontweight="bold", color=ink, pad=14)
ax.legend(
    loc="lower right", bbox_to_anchor=(1, 1.015), ncol=4, frameon=False, fontsize=10
)
ax.text(
    0.0,
    -0.245,
    "Dates mark event starts. Green band covers predictions within ±50%.",
    transform=ax.transAxes,
    color=gray,
    fontsize=10,
)
a = fig.add_subplot(grid[1, 0])
d = classes[classes.case == "mobile"]
a.bar(d.particle, d.out_hill_t, color=teal, width=0.63, label="Exported")
a.bar(
    d.particle,
    d.closing_hill_t,
    bottom=d.out_hill_t,
    color="#d99147",
    width=0.63,
    label="In bed at end",
)
a.set_title(
    "Hillslope supply by class, 1980–92",
    loc="left",
    fontweight="bold",
    color=ink,
    pad=12,
)
a.set_xticks(range(1, 6), ["Clay", "Silt", "Small agg.", "Large agg.", "Sand"])
a.set_ylabel("Tonnes")
a.legend(frameon=False, loc="upper left")
a.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
a.set_ylim(0, 2500)
b = fig.add_subplot(grid[1, 1])
pair = history.loc[["classes", "fresh_first"]]
for idx, (name, color) in enumerate(
    [("Class budgets", teal), ("Fresh erosion first", blue)]
):
    row = pair.iloc[idx]
    arr = row[["sim_t", "release_t", "closing_t"]].values.astype(float)
    centers = np.arange(3) + 0.36 * (idx - 0.5)
    b.bar(centers, arr, color=color, width=0.33, label=name)
    for x0, y in zip(centers, arr, strict=True):
        b.text(x0, y + 470, f"{y:,.0f}", ha="center", color=ink, fontsize=9)
b.set_title(
    "Same export, different bed histories",
    loc="left",
    fontweight="bold",
    color=ink,
    pad=12,
)
b.set_xticks(range(3), ["Export", "Gross release", "Final stock"])
b.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
b.set_ylim(0, 24500)
b.set_ylabel("Tonnes")
b.legend(frameon=False, ncol=2, loc="upper left", fontsize=9)
for axis in fig.axes:
    axis.spines[["top", "right", "left"]].set_visible(False)
    axis.spines["bottom"].set_color("#bac8cd")
    axis.grid(True, axis="y", which="major", color="#dee6e8", lw=0.7)
    axis.set_axisbelow(True)
    axis.tick_params(axis="both", length=0, pad=5, colors=ink)
fig.text(
    0.088,
    0.03,
    "Gross release includes repeated visits to the bed. Export counts each grain only once at the outlet.",
    fontsize=10,
    color=gray,
)
fig.savefig(folder / "storage.png", dpi=165)
