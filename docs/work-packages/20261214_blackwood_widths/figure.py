"""Compare the size of the geometry correction with the simulated response."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
w = pd.read_csv(sys.argv[2])
part = pd.read_csv(root / "partition.csv", index_col="group")
ink, blue, green = "#153248", "#587694", "#00786b"
plt.rcParams.update(
    {
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "font.size": 10,
    }
)
fig, (left, right) = plt.subplots(
    1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1, 1.22]}
)
fig.subplots_adjust(left=0.075, right=0.97, top=0.76, bottom=0.205, wspace=0.48)
fig.text(
    0.045,
    0.91,
    "Blackwood Creek  /  Correcting Bieger channel widths",
    size=18,
    weight="bold",
)
fig.text(
    0.045,
    0.847,
    "306 channels    •    Fixed hillslope hydrology    •    USGS 10336660    •    January 1986 to September 1992",
    size=11,
)
for key, c, off, marker in [
    ("archived_wepp_m", blue, -0.095, "s"),
    ("rebuilt_wepp_m", green, 0.095, "o"),
]:
    stats = w.groupby("strahler_order")[key].agg(["min", "max", "median"])
    x = stats.index + off
    left.vlines(x, stats["min"], stats["max"], colors=c, linewidth=3)
    left.scatter(
        x, stats["median"], marker=marker, s=67, edgecolors="white", c=c, zorder=3
    )
left.set(
    xlim=(0.45, 4.55),
    ylim=(0, 5.85),
    xticks=range(1, 5),
    xlabel="Strahler order",
    ylabel="Routed width (m)",
)
left.set_title("Width ranges and medians", weight="bold", loc="left", pad=14)
groups = ["no_runoff", "floods", "other_events"]
for offset, key, c, label in [
    (-0.24, "obs_kg", ink, "USGS"),
    (0, "archived_19_kg", blue, "Archived"),
    (0.24, "fixed_19_kg", green, "Corrected"),
]:
    a = part.loc[groups, key] / 1000
    rect = right.barh(np.arange(3) + offset, a, height=0.195, color=c, label=label)
    right.bar_label(rect, labels=[f"{value:,.1f}" for value in a], padding=5)
right.set_yticks(range(3), ["No runoff¹", "Two largest\nfloods", "Other 15\nevents"])
right.set(xlim=(0, 6250), ylim=(2.5, -0.5), xlabel="Outlet sediment (tonnes)")
right.legend(frameon=False, loc="upper right", fontsize=9)
right.set_title("Sediment loads at 19 Pa", weight="bold", loc="left", pad=14)
for ax, axis in [(left, "y"), (right, "x")]:
    ax.grid(axis=axis, color="#dbe6e9", lw=0.7)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6)
    ax.set_axisbelow(True)
fig.text(
    0.045,
    0.04,
    "¹ 1,729 days outside events with no hillslope surface runoff. USGS measures suspended sediment. WEPP reports total export.",
)
fig.savefig(root / "widths.png", dpi=130)
