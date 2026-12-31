"""Build figures from the audited hourly and daily series in scratch."""

import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from consequences import get
from matplotlib.ticker import PercentFormatter

INK = "#17283c"
TEAL = "#00776d"
BLUE = "#4c51a5"
GRID = "#dae1eb"


def panel(ax, title, units):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", pad=10, color=INK)
    ax.set_ylabel(units)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=GRID)
    for s in ["top", "right", "left"]:
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(length=0, pad=6)


def winter(work):
    heat = pd.read_csv(work / "heat.csv")
    fig, axs = plt.subplots(3, 1, figsize=(10, 7), sharex=True)
    fig.subplots_adjust(left=0.09, right=0.96, top=0.83, bottom=0.10, hspace=0.45)
    fig.text(
        0.09,
        0.95,
        "How the Cedar frost histories separate",
        fontsize=18,
        fontweight="bold",
    )
    fig.text(
        0.09,
        0.91,
        "Column 25   /   48–50 m from the divide   /   2 m soil, 1 m surface   /   February 1997",
        fontsize=11,
    )
    for ax, field, title in zip(
        axs,
        ["pond_m", "front_end_m", "surface_ice_end_m"],
        [
            "Ponded thaw water at hour opening",
            "Soil frost-front depth at hour close",
            "Surface ice at hour close",
        ],
    ):
        panel(ax, title, "mm")
        for k, color, style in ((8, TEAL, "-"), (16, BLUE, "--")):
            x = heat.loc[(heat.clock == k) & heat.day.between(38, 42)]
            hour = (x.day - 38) * 24 + x.hour
            ax.plot(
                hour - (field == "pond_m"),
                x[field] * 1000,
                ls=style,
                color=color,
                label=f"{k} intervals/h",
                lw=2.1,
            )
        ax.axvline(46, color=INK, lw=1, alpha=0.6)
        ax.set_ylim(bottom=-ax.get_ylim()[1] * 0.04)
        ax.set_xlim(0, 120)
    axs[0].legend(loc="upper right", frameon=False, ncol=2)
    axs[0].text(48, 1.25, "Feb 8, hour 22", fontsize=10)
    axs[2].set_xticks(np.arange(0, 120, 24), [f"Feb {d}" for d in range(7, 12)])
    fig.text(
        0.09,
        0.02,
        "Time marks denote midnight at the start of each day. The vertical line marks the first different front.",
        fontsize=10,
    )
    fig.savefig(work / "winter.png", dpi=160)
    plt.close(fig)


def distribution(work):
    x = [get(work, ("cedar", "integrated", 8, n)) for n in [40, 80, 160]]
    keep = pd.concat([a.surface for a in x], axis=1).max(axis=1) >= 10
    fig, axs = plt.subplots(1, 2, figsize=(11, 4.8), sharey=True)
    fig.subplots_adjust(left=0.09, right=0.97, top=0.72, bottom=0.20, wspace=0.12)
    fig.text(
        0.09, 0.91, "Cedar runoff on the same 343 days", fontsize=18, fontweight="bold"
    )
    fig.text(
        0.09,
        0.84,
        "1982–2002   /   ≥10 mm on any uniform grid   /   0.5 m surface, 8 intervals per hour",
        fontsize=11,
    )
    for ax, field, title in zip(
        axs, ["surface", "peak"], ["Daily surface export", "Largest hourly rate"]
    ):
        panel(ax, title, "Absolute difference" if ax == axs[0] else "")
        for a, b, color, ls, label in [
            (x[0], x[1], BLUE, "--", "2 m vs 1 m"),
            (x[1], x[2], TEAL, "-", "1 m vs 0.5 m"),
        ]:
            diff = np.sort((a[field][keep] / b[field][keep] - 1).abs())
            ax.plot(
                np.arange(len(diff)) * 100 / (len(diff) - 1),
                diff,
                color=color,
                ls=ls,
                lw=2.25,
                label=label,
            )
        ax.axhline(0.05, color=INK, lw=1, alpha=0.6)
        ax.set_xlim(0, 101)
        if ax is axs[-1]:
            ax.set_ylim(bottom=0)
        ax.yaxis.set_major_formatter(PercentFormatter(1, decimals=0))
        ax.set_xlabel("Percentile across days")
    axs[0].legend(loc="upper left", frameon=False)
    fig.text(
        0.09,
        0.035,
        "Percentages use the finer value. Each curve is sorted separately. The 5% line is descriptive.",
        fontsize=10,
    )
    fig.savefig(work / "distribution.png", dpi=160)
    plt.close(fig)


if __name__ == "__main__":
    plt.rcParams.update(
        {
            "font.size": 10,
            "text.color": INK,
            "axes.labelcolor": INK,
            "xtick.color": INK,
            "ytick.color": INK,
        }
    )
    root = Path(sys.argv[1])
    distribution(root)
    winter(root)
