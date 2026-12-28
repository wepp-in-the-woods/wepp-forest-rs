"""Plot the two spill onsets from the offline hourly reductions."""

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

root = Path(sys.argv[1])
with (root / "midnight.csv").open() as f:
    rows = list(csv.DictReader(f))
ink = "#172f39"
plt.rcParams.update(
    {
        "font.size": 10,
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
    }
)
fig, axes = plt.subplots(2, 1, figsize=(10, 5.9))
fig.subplots_adjust(left=0.095, right=0.97, top=0.79, bottom=0.11, hspace=0.70)
fig.text(
    0.045, 0.932, "When does recharge return to the reach?", fontsize=17, weight="bold"
)
for ax, title, center in zip(
    axes,
    [
        "Blackwood  ·  Reach 261  ·  February 1996",
        "Cedar  ·  Reach 371  ·  October 1994",
    ],
    ["1996-02-05", "1994-10-27"],
    strict=True,
):
    data = [row for row in rows if row["center"] == center]
    assert len(data) == 96
    for x in range(0, 96, 24):
        ax.axvline(x, color="#aabfc2", lw=0.8)
    ax.stairs(
        [float(row["recharge_m3"]) for row in data],
        fill=True,
        color="#d7e2e6",
        label="Hill recharge",
    )
    for key, label, color, ls in [
        ("daily_local_m3", "Daily spring + spill", "#00745d", "-"),
        ("hourly_local_m3", "Hourly spring + spill", "#ab4606", "--"),
    ]:
        ax.stairs(
            [float(row[key]) for row in data],
            baseline=None,
            color=color,
            ls=ls,
            lw=2.2,
            label=label,
        )
    ax.set_title(title, loc="left", weight="bold", fontsize=11, pad=9)
    ax.set_ylabel("m³/h")
    ax.set_xlim(0, 96)
    ax.set_ylim(bottom=0)
    ax.set_xticks(range(12, 96, 24), [r["date"][5:] for r in data[::24]])
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4))
    ax.tick_params(length=0, pad=6)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e2ebee")
fig.legend(
    *axes[0].get_legend_handles_labels(),
    loc="upper left",
    bbox_to_anchor=(0.035, 0.91),
    frameon=False,
    ncol=3,
)
fig.text(
    0.045,
    0.022,
    "Local inflow before routing   •   0.6 m test depth   •   Vertical lines mark midnight   •   Different volume scales",
    color="#49636b",
    fontsize=9,
)
fig.savefig(root / "timing.png", dpi=150)
