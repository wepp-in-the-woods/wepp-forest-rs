"""Plot the day's controlled comparison and the full-history responses."""

import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(sys.argv[1])
data = pd.read_csv(root / "hourly.csv")
h = pd.read_csv(root / "histories.csv")
h = h[(h.case == "baseline") & (h.scenario == "undisturbed")]
fig, (a, b) = plt.subplots(
    1, 2, figsize=(12, 5.6), gridspec_kw={"width_ratios": [1.05, 1]}
)
fig.subplots_adjust(top=0.74, bottom=0.22, left=0.07, right=0.97, wspace=0.31)
ink, blue, red, green = "#172f42", "#306294", "#ad4c1b", "#087463"
fig.text(
    0.034,
    0.907,
    "Changing the release hour changes erosion",
    fontsize=20,
    weight="bold",
    color=ink,
)
fig.text(
    0.035,
    0.836,
    "Undisturbed Topanga hillslopes   /   Current model compared with an even release to the top soil layer",
    color="#425d72",
    fontsize=11,
)
for ax in (a, b):
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=6, colors=ink)
a.grid(axis="y", color="#e0e6eb")
a.set_title("Surface return on Hill 106", loc="left", color=ink, weight="bold", pad=15)
a.set(
    xlim=(0.5, 24.8),
    ylim=(0, 3.35),
    xticks=[1, 4, 8, 12, 16, 20, 24],
    xlabel="Balance hour",
    ylabel="Hourly return (mm)",
)
for mode, hist, label, color in [
    ("legacy", "continuous", "Current", red),
    ("uniform", "same_start", "Even release", green),
]:
    s = data[(data["mode"] == mode) & (data.history == hist)]
    a.plot(s.hour, s.return_mm, color=color, label=label, linewidth=2.4)
    k = s.return_mm.idxmax()
    a.scatter(s.hour[k], s.return_mm[k], s=43, color=color, zorder=4)
    a.annotate(
        f"{s.return_mm[k]:.3f}",
        (s.hour[k], s.return_mm[k]),
        xytext=((-4, 8) if mode == "legacy" else (0, 10)),
        ha="right" if mode == "legacy" else "left",
        textcoords="offset points",
        color=color,
        weight="bold",
    )
    assert round(s.return_mm.sum(), 3) == 43.253
a.legend(frameon=False, ncols=2, loc="upper left", bbox_to_anchor=(0, 1.02))
a.text(
    0.04,
    0.135,
    "Both runs returned 43.253 mm\non 15 February 1986.",
    color=ink,
    transform=a.transAxes,
)
b.set_title(
    "Change over 45 years on 131 hills", loc="left", color=ink, weight="bold", pad=15
)
b.grid(axis="x", color="#e0e6eb")
b.axvline(0, color="#8094a1", lw=1)
for k, (metric, label, color) in enumerate(
    [("delivery_kg_m", "Sediment delivery", green), ("q_mm", "Runoff", blue)]
):
    v = h.pivot(index="hill", columns="mode", values=metric)
    x = 100 * (v.uniform / v.legacy - 1)
    pct = 100 * (v.uniform.sum() / v.legacy.sum() - 1)
    # Rank and stagger points for visibility. Vertical position carries no units.
    b.scatter(
        x.sort_values(),
        k + (np.arange(len(x)) % 7 - 3) * 0.048,
        alpha=0.46,
        s=16,
        linewidths=0,
        c=color,
    )
    b.scatter(pct, k, marker="D", s=85, edgecolor="white", color=color, zorder=3)
    b.text(
        -40, k + 0.27, f"{label}   {pct:+.2f}%", color=color, weight="bold", fontsize=11
    )
b.set(
    yticks=[],
    ylim=(-0.36, 1.53),
    xlim=(-41, 3),
    xticks=[-40, -30, -20, -10, 0],
    xlabel="Change from current model (%)",
)
fig.text(
    0.036,
    0.052,
    "Left uses identical opening stocks. Right shows individual hills (dots) and the change in their unweighted mean (diamonds).",
    fontsize=10,
    color="#425d72",
)
fig.savefig(root / "timing.png", dpi=140)
