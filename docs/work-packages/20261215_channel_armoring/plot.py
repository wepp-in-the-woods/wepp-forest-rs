"""Visual comparison of the two gauged watersheds on later dates."""

import sys
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

from cases import ALPHAS

out = Path(sys.argv[1]) / "report"
d = pd.read_csv(out / "stress.csv").query("period=='test' and order==0")
s = pd.read_csv(out / "scores.csv").query("period=='test'")
ink = "#19334b"
orange = "#c45521"
teal = "#007978"
purple = "#8363a1"
fig, axes = plt.subplots(3, 2, figsize=(11.5, 10.5), height_ratios=[1.1, 1, 1])
fig.subplots_adjust(
    top=0.836, bottom=0.098, hspace=0.49, wspace=0.29, left=0.106, right=0.961
)
fig.text(
    0.06,
    0.946,
    "Can shear stress separate the events?",
    size=20,
    color=ink,
    weight="bold",
)
fig.text(
    0.06,
    0.908,
    "Later years   /   Blackwood 1986–92 and South Fork Bull Run 1985–86",
    size=11,
    color=ink,
)
fig.text(
    0.06,
    0.872,
    "Each line spans the 10th–90th percentiles of normalized shear, weighted by channel detachment. Dots mark medians.",
    size=10,
    color=ink,
)
for j, (site, name) in enumerate(
    [("black", "Blackwood Creek"), ("bull", "South Fork Bull Run")]
):
    ax = axes[0, j]
    ax.set_title(name, weight="bold", size=13, loc="left", color=ink)
    a = d[d.site == site].set_index("group")
    for i, (group, desc, color) in enumerate(
        [
            ("slow", "No new surface input", ink),
            ("unmatched", "Unmatched", orange),
            ("observed", "Observed events", teal),
            ("largest_two", "Largest two", purple),
        ]
    ):
        r = a.loc[group]
        ax.plot([r.p10, r.p90], [i, i], color=color, lw=2)
        ax.plot(r.p50, i, "o", color=color, ms=7)
        ax.text(r.p90 + 0.2, i, f"{r.p50:.2f}", va="center", fontsize=9, color=color)
    ax.set_ylim(-0.5, 3.5)
    ax.set_xlim(0, 16 if j == 0 else 5.5)
    ax.set_yticks([0, 1, 2, 3], ["No surface", "Unmatched", "Observed", "Largest two"])
    ax.set_xlabel("Applied shear / critical shear", color=ink)
    for row, (key, title) in enumerate(
        [
            ("hits", "Observed events within ±50%"),
            ("outside_sim_kg", "Export outside observed events (t)"),
        ],
        1,
    ):
        ax = axes[row, j]
        ax.set_title(title, size=11, weight="bold", color=ink, loc="left")
        for family, text, color in [
            ("fixed", "Original K", teal),
            ("refit", "K fitted on earlier events", orange),
        ]:
            x = s[(s.family == family) & (s.site == site)].sort_values("alpha")
            ax.plot(
                range(8),
                x[key] / (1000 if row == 2 else 1),
                "o-",
                color=color,
                label=text,
                lw=2,
                ms=5,
            )
        if row == 2:
            ax.axhline(x.outside_obs_kg.iloc[0] / 1000, color=ink, ls="--", lw=1.5)
            ax.set_xlabel("Armoring coefficient α", color=ink)
        else:
            ax.set_ylim(-0.4, 10.5)
            ax.set_yticks(range(0, 11, 2))
        ax.set_xticks(range(8), [f"{v:g}" for v in ALPHAS])
        ax.set_ylim(bottom=0 if row == 2 else -0.4)
for i, ax in enumerate(axes.flat):
    ax.spines[:].set_visible(False)
    ax.grid(axis="x" if i < 2 else "y", color="#d9e2e9")
    ax.set_axisbelow(True)
    ax.tick_params(length=0, pad=5, colors=ink, labelsize=9)
fig.legend(
    handles=[
        Line2D([], [], color=teal, marker="o", label="Original K"),
        Line2D([], [], color=orange, marker="o", label="K fitted on earlier events"),
        Line2D([], [], color=ink, ls="--", label="USGS suspended load"),
    ],
    loc="lower center",
    bbox_to_anchor=(0.5, 0.014),
    ncol=3,
    frameon=False,
)
fig.savefig(out / "comparison.png", dpi=165)
