"""Plot coupled water and timing evidence only, from local tables."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from sync_build import BASE

W = Path(sys.argv[1])
NEW = "#00796b"
OLD = "#4c5394"
INK = "#1e293b"
GRAY = "#627086"
plt.rcParams.update(
    {
        "font.size": 10,
        "text.color": INK,
        "axes.labelcolor": INK,
        "xtick.color": GRAY,
        "ytick.color": GRAY,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#bccad5",
        "axes.axisbelow": True,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 12,
    }
)
ev = pd.read_csv(W / "storms.csv").query("arm=='integrated'").set_index(["run", "date"])
old = pd.read_csv(BASE / "d5/half_events.csv").set_index(["run", "date"])
swap = pd.read_csv(W / "integrated/swap.csv")
fig, axes = plt.subplots(2, 2, figsize=(11, 8))
fig.subplots_adjust(
    left=0.083, right=0.965, top=0.81, bottom=0.12, hspace=0.56, wspace=0.23
)
fig.text(
    0.046,
    0.947,
    "Coupled soil refinement on the 80 m planes",
    fontsize=18,
    weight="bold",
)
fig.text(
    0.046,
    0.911,
    "Experimental D5  •  27 December 2026 UTC  •  Hourly forcing  •  8 soil intervals/h unless indicated",
    color=GRAY,
)
fig.legend(
    handles=[
        Line2D([], [], color=OLD, ls="--", marker="s", label="D5c cascade"),
        Line2D([], [], color=NEW, marker="o", label="Integrated, synchronized"),
    ],
    loc="upper left",
    bbox_to_anchor=(0.035, 0.899),
    frameon=False,
    ncols=2,
)


def line(ax, x, y, kind):
    color = NEW if kind else OLD
    ax.plot(
        x,
        y,
        marker="o" if kind else "s",
        ls="-" if kind else "--",
        color=color,
        lw=2,
        ms=6,
    )


def spatial(ax, b, day, name):
    for kind, data in enumerate([old, ev]):
        values = [data.at[(f"0.5-8/{b}/D-room-{n}", day), name] for n in (40, 80, 160)]
        line(ax, [0, 1, 2], values, kind)
    ax.set_xticks([0, 1, 2], ["2", "1", "0.5"])
    ax.set_xlabel("Soil spacing (m)  •  0.5 m surface")
    ax.set_xlim(-0.15, 2.15)
    ax.grid(axis="y", color="#dbe3ec")
    ax.set_ylabel("Terminal export (mm)")


ax = axes[0, 0]
spatial(ax, "blackwood", "1997-01-01", "surface")
ax.set_title("Blackwood  ·  January 1, 1997 surface water")
ax = axes[1, 0]
spatial(ax, "cedar", "1999-11-25", "surface")
ax.set_title("Cedar  ·  November 25, 1999 surface water")

ax = axes[0, 1]
levels = [2.0, 1.0, 0.5]
matrix = (
    swap.pivot(index="grid_m", columns="prior_grid_m", values="surface_mm")
    .loc[levels, levels]
    .values
)
ax.imshow(matrix, cmap="GnBu", aspect="auto", vmin=matrix.min() - np.ptp(matrix) * 0.12)
ax.set_xticks(range(3), ["2", "1", "0.5"])
ax.set_yticks(range(3), ["2", "1", "0.5"])
ax.set_xlabel("Spacing that produced the December liquid profile (m)")
ax.set_ylabel("January solver (m)")
ax.set_title("Blackwood  ·  Crossed surface export (mm)")
for (i, j), v in np.ndenumerate(matrix):
    ax.text(
        j,
        i,
        f"{v:.3f}",
        ha="center",
        va="center",
        color="white" if v > matrix.min() + 0.55 * np.ptp(matrix) else INK,
        weight="bold" if i == j else "normal",
        fontsize=12,
    )
ax = axes[1, 1]
data = pd.read_csv(BASE / "d5_integrated/transport.csv").query(
    "case=='pulse' and dx==0.5 and steps>=8"
)
for kind, x in data.groupby("limited"):
    line(ax, np.arange(len(x)), x["mean"] - 80.5, kind)
ax.set_xticks(np.arange(5), ["8", "16", "32", "60", "120"])
ax.set_xlabel("Soil intervals per hour")
ax.set_ylabel("Centroid error (h)")
ax.axhline(0, color=GRAY, lw=0.8, zorder=0)
ax.grid(axis="y", color="#dbe3ec")
ax.set_title("Unit pulse  ·  0.5 m soil, 1 m/h translation")
fig.text(
    0.046,
    0.029,
    "Synthetic planes with complete prior histories. Pulse timing uses the analytical centroid of 80.5 h. Bold matrix entries retain their own liquid.",
    color=GRAY,
    fontsize=9,
)
fig.savefig(W / "comparison.png", dpi=160)
