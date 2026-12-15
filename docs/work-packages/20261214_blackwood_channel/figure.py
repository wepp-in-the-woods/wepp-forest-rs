"""Show the distribution of reach sources and the erodibility tradeoff."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
r = pd.read_csv(root / "reaches.csv")
scores = pd.read_csv(root / "scores.csv", index_col="trial")
ink, blue, orange, green = "#16354a", "#276e9b", "#bf5228", "#218574"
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
    1, 2, figsize=(12, 5.8), gridspec_kw={"width_ratios": [1, 1.12]}
)
fig.subplots_adjust(left=0.075, right=0.965, top=0.76, bottom=0.2, wspace=0.49)
fig.text(
    0.05,
    0.91,
    "Blackwood Creek  /  Sediment from channel erosion",
    size=18,
    weight="bold",
)
fig.text(
    0.05,
    0.845,
    "Calibrated hydrology    •    USGS 10336660    •    306 reaches    •    586 hillslopes",
    size=11,
)
for pa, c in [(19, blue), (10, orange)]:
    mass = (
        r.loc[r.pa == pa, "detached_kg"].sort_values(ascending=False).to_numpy() / 1000
    )
    n = (mass > 0).sum()
    left.plot(
        np.arange(len(mass) + 1),
        np.r_[0, mass.cumsum()],
        color=c,
        lw=2.6,
        label=f"{pa} Pa   ·   {n} eroding reaches",
    )
    left.scatter(n, mass.sum(), color=c, s=40, zorder=4)
left.set(
    xlim=(0, 306),
    ylim=(0, 10.5),
    xlabel="Reaches ranked by detachment, highest first",
    ylabel="Cumulative detachment (tonnes)",
)
left.legend(frameon=False, loc="lower right")
left.set_title("1 May 1987  /  No hillslope runoff", loc="left", weight="bold", pad=15)
fields = ["no_runoff_kg", "floods_kg", "other_events_kg"]
for offset, key, c, label in [
    (-0.24, "obs", ink, "USGS"),
    (0, "t19", blue, "Original erodibility"),
    (0.24, "low19", green, "One-tenth erodibility"),
]:
    val = scores.loc[key, fields].to_numpy(dtype=float) / 1000
    rect = right.barh(np.arange(3) + offset, val, height=0.205, color=c, label=label)
    right.bar_label(rect, labels=[f"{x:,.0f}" for x in val], padding=5)
right.set_yticks(range(3), ["No runoff¹", "Two largest\nfloods", "Other 15\nevents"])
right.set(xlim=(0, 6100), ylim=(2.5, -0.5), xlabel="Outlet sediment (tonnes)")
right.legend(frameon=False, loc="upper right", fontsize=9)
right.set_title("1986–92 validation  /  19 Pa", loc="left", weight="bold", pad=15)
for ax, axis in [(left, "y"), (right, "x")]:
    ax.grid(axis=axis, color="#dbe6e9", lw=0.75)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6)
    ax.set_axisbelow(True)
fig.text(
    0.05,
    0.04,
    "¹ 1,729 days outside events with no hillslope surface runoff. USGS measures suspended sediment. WEPP reports total export.",
    size=10,
)
fig.savefig(root / "sources.png", dpi=140)
