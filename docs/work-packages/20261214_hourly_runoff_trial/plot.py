"""Plot fixed storm cohorts and component timing on representative days."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
out = root / "report"
peaks = pd.read_csv(out / "peaks.csv")
hours = pd.read_csv(out / "hours.csv")
ink = "#1a3246"
grey = "#51657a"
colors = ["#ad5d31", "#677990", "#07837a", "#663b91"]
plt.rcParams.update(
    {
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": grey,
        "ytick.color": grey,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#c0cdd8",
        "font.size": 10,
    }
)
fig, axes = plt.subplots(2, 3, figsize=(12.4, 7.8))
fig.subplots_adjust(
    top=0.815, bottom=0.13, left=0.068, right=0.975, hspace=0.54, wspace=0.24
)
fig.text(0.04, 0.941, "When does the peak change?", fontsize=20, weight="bold")
fig.text(
    0.04,
    0.89,
    "Median and 99th percentile of peak runoff on the same simulated days, grouped by current Rust source.",
    color=grey,
    fontsize=11,
)
for col, (src, title) in enumerate(
    [
        ("return", "Soil return only"),
        ("mixed", "Both sources"),
        ("storm", "Direct flow only"),
    ]
):
    ax = axes[0, col]
    for j, (key, label) in enumerate(
        [
            ("261010", "Oct 10"),
            ("control", "Rust"),
            ("hourly", "Hourly"),
            ("direct", "Hybrid"),
        ]
    ):
        row = peaks[(peaks.model == key) & (peaks["sample"] == src)].iloc[0]
        x = np.array([0, 1]) + (j - 1.5) * 0.19
        ax.bar(x, [row["median"], row.p99], width=0.17, color=colors[j], label=label)
    ax.set_xticks([0, 1], ["Median", "99th percentile"])
    ax.set_title(
        f"{title}   ·   {int(row.n):,} days", fontsize=11, loc="left", weight="bold"
    )
    ax.set_ylim(0, ax.get_ylim()[1] * 1.16)
    if col == 0:
        ax.legend(
            frameon=False, ncol=2, loc="upper left", fontsize=8.5, columnspacing=1
        )
        ax.set_ylabel("Peak runoff (mm/h)")
    ax = axes[1, col]
    i = [93, 42, 44][col]
    for v, color, label in [
        ("control", colors[1], "Uniform input"),
        ("hourly", colors[2], "Timed input"),
    ]:
        d = hours[(hours.id == i) & (hours.trial == v)]
        ax.stairs(d.combined_mm, range(25), color=color, lw=2, label=label)
    ax.set_title(
        f"Hill {i}   ·   {d.date.iloc[0]}", fontsize=11, loc="left", weight="bold"
    )
    ax.set_xlim(0, 24)
    ax.set_xticks(range(0, 25, 4))
    ax.set_xlabel("Model hour")
    ax.set_ylim(bottom=0)
    if col == 0:
        ax.legend(loc="upper right", fontsize=9, frameon=False)
        ax.set_ylabel("Hourly runoff (mm)")
for ax in axes.flat:
    ax.set_axisbelow(True)
    ax.grid(axis="y", lw=0.6, color="#dde5ea")
    ax.tick_params(length=0, pad=5)
fig.text(
    0.04,
    0.048,
    "Hybrid retains the larger of the routed direct peak and the combined hourly mean. Lower panels show hourly depths under each soil schedule.",
    fontsize=9,
    color=grey,
)
fig.savefig(out / "trial.png", dpi=160)
