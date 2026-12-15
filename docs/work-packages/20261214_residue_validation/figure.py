"""Plot schedule sensitivity for peaks and days of high sediment discharge."""

import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(sys.argv[1])
s = pd.read_csv(root / "scores.csv").set_index(["site", "metric", "period", "mode"])
fig, (a, b) = plt.subplots(
    1, 2, figsize=(12, 5.75), gridspec_kw={"width_ratios": [1.12, 1]}
)
fig.subplots_adjust(left=0.177, right=0.962, top=0.705, bottom=0.235, wspace=0.44)
ink, blue, green, line = "#193849", "#364f88", "#007b62", "#d8e2e9"
fig.text(
    0.034,
    0.9,
    "Even release lowers peak error at Cedar and raises annual peak error elsewhere",
    color=ink,
    fontsize=16,
    weight="bold",
)
fig.text(
    0.035,
    0.827,
    "Paired watershed runs with fixed parameters   /   Observed discharge and suspended sediment from USGS",
    color=ink,
    fontsize=11,
)
for ax in [a, b]:
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=6, colors=ink)
    ax.set_axisbelow(True)
a.grid(axis="x", color=line)
b.grid(axis="y", color=line)
a.set_title("Peak discharge error", loc="left", pad=15, weight="bold", color=ink)
b.set_title(
    "Export on high sediment days", loc="left", pad=15, weight="bold", color=ink
)
groups = [
    ("cedar", "complete", "Cedar · daily"),
    ("cedar", "upper5", "Cedar · top 5%"),
    ("cedar", "storm", "Cedar · storms"),
    ("cedar", "annual", "Cedar · annual"),
    ("10336660", "annual", "Blackwood · annual"),
    ("14139800", "annual", "Bull Run · annual"),
]
modes = [("current", "Current", blue), ("even", "Even release", green)]
for i, (site, period, label) in enumerate(groups):
    for k, (mode, _, color) in enumerate(modes):
        r = s.loc[(site, "peak", period, mode)].rmse
        y = i + (k - 0.5) * 0.35
        a.barh(y, r, height=0.275, color=color)
        a.text(r + 0.28, y, f"{r:.2f}", va="center", color=color, fontsize=8.8)
a.set(
    yticks=range(len(groups)),
    yticklabels=[x[-1] for x in groups],
    xticks=[0, 5, 10, 15, 20],
    xlim=(0, 21),
    ylim=(5.52, -0.5),
    xlabel="Root mean square error (m³/s)",
)
x = np.arange(2)
for j, (mode, label, color) in enumerate([("obs", "USGS suspended", ink), *modes]):
    vals = []
    for site in ["10336660", "14139800"]:
        row = s.loc[(site, "sed", "upper5", "current" if mode == "obs" else mode)]
        vals.append((row.observed_sum if mode == "obs" else row.model_sum) / 1e6)
    bars = b.bar(x + (j - 1) * 0.25, vals, width=0.225, label=label, color=color)
    b.bar_label(bars, fmt="%.2f", padding=3, color=color, fontsize=9)
b.set(
    xticks=x,
    xticklabels=["Blackwood Creek", "South Fork Bull Run"],
    ylabel="Cumulative mass (thousand tonnes)",
    ylim=(0, 15),
)
handles, labels = b.get_legend_handles_labels()
fig.legend(
    [handles[i] for i in [1, 2, 0]],
    [labels[i] for i in [1, 2, 0]],
    loc="lower left",
    bbox_to_anchor=(0.025, 0.075),
    frameon=False,
    ncol=3,
    fontsize=10,
)
fig.text(
    0.035,
    0.042,
    "High sediment days are the top 5% by observed load at each gauge. Simulations include all exported sediment. USGS reports the suspended fraction.",
    fontsize=9.7,
    color=ink,
)
fig.savefig(root / "validation.png", dpi=145)
