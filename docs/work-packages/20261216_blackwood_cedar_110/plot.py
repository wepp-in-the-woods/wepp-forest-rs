"""Plot gauge comparisons and Blackwood snow and sediment sensitivity."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from compare import dated
from matplotlib import dates
from replay import rain, rock

root, dest = (Path(p) for p in sys.argv[1:3])
scores = pd.read_csv(dest / "flow.csv")
ink = "#172d40"
colors = [ink, "#5166bc", "#c25517", "#00816e"]
plt.rcParams.update(
    {
        "font.size": 10,
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "axes.spines.right": False,
        "axes.spines.top": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#becbd2",
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.titlepad": 10,
    }
)


def style(ax):
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e4eaee")
    ax.tick_params(length=0, pad=6)
    ax.margins(x=0.01)


def series(ax, x, y, j, label):
    ax.plot(
        x,
        y,
        linestyle=["-", "--", "-", (0, (4, 1, 1, 1))][j],
        color=colors[j],
        lw=[2, 1.8, 2, 2][j],
        label=label,
        zorder=[3, 5, 2, 4][j],
    )


def label(case):
    tag = case[4:]
    if tag in rock:
        return f"Bedrock ×{rock[tag]:g}"
    if tag == "kcb105":
        return "Kcb 1.05"
    p, _, t = rain[tag]
    return f"{t:g} °C, precipitation +{p - 100}%".replace("-", "−")


def title(fig, text, subtitle):
    fig.text(0.075, 0.946, text, fontsize=19, weight="bold")
    fig.text(0.075, 0.904, subtitle, fontsize=11, color="#445e70")


def save(fig, name):
    fig.savefig(dest / (name + ".png"), dpi=155, facecolor="white")
    plt.close(fig)


fig, axes = plt.subplots(2, 2, figsize=(12.8, 8.0))
fig.subplots_adjust(
    left=0.077, right=0.967, bottom=0.10, top=0.77, hspace=0.45, wspace=0.21
)
title(
    fig,
    "Daily flow at Blackwood and Cedar",
    "Monthly means on the later gauge dates and daily means during two floods. Each trial ranks first on its earlier training dates.",
)
for i, (site, name, start, end, years) in enumerate(
    [
        ("black", "Blackwood", "1986-02-11", "1986-03-16", "1986–92"),
        ("cedar", "Cedar", "1999-11-16", "1999-12-06", "1995–2003"),
    ]
):
    df = dated(root / (site + "-daily.csv"))
    later = df[df.period == "test"]
    table = scores[scores.site == site].pivot(
        index="case", columns="period", values="kge"
    )
    trial = table.drop(["old-ref", "new-bridge"]).fit.idxmax()
    ax, bx = axes[:, i]
    for a in [ax, bx]:
        style(a)
        a.set_ylabel("Discharge (m³/s)")
    ax.set_title(f"{name}   /   {years}")
    bx.set_title(("February and March 1986", "November 1999")[i])
    for j, (col, legend) in enumerate(
        zip(
            ["q", "old-ref_q", "new-ref_q", trial + "_q"],
            ["Gauge", "1.0.0", "1.1.0", label(trial)],
            strict=True,
        )
    ):
        y = later[col].groupby(later.index.month).mean()
        series(ax, y.index, y, j, legend)
        y = later[col].loc[start:end]
        series(bx, y.index, y, j, legend)
    ax.set_ylim(bottom=0)
    bx.set_ylim(bottom=0)
    ax.legend(
        loc="lower left",
        bbox_to_anchor=(-0.015, 1.12),
        frameon=False,
        ncol=4,
        handlelength=1.9,
        columnspacing=1,
        fontsize=9,
    )
    ax.set_xticks(
        range(1, 13),
        [
            "Jan",
            "Feb",
            "Mar",
            "Apr",
            "May",
            "Jun",
            "Jul",
            "Aug",
            "Sep",
            "Oct",
            "Nov",
            "Dec",
        ],
    )
    bx.xaxis.set_major_locator(dates.DayLocator(interval=5 if i == 0 else 4))
    bx.xaxis.set_major_formatter(dates.DateFormatter("%b %d"))
fig.text(
    0.075,
    0.024,
    "The two releases use the same basin settings. Green shows a separate 1.1.0 trial. The final gauge year ends on 29 September.",
    fontsize=10,
)
save(fig, "flows")

fig, axes = plt.subplots(2, 2, figsize=(12.8, 8.0))
fig.subplots_adjust(
    left=0.078, right=0.965, bottom=0.11, top=0.80, hspace=0.5, wspace=0.24
)
title(
    fig,
    "Blackwood   /   Where the flood water went",
    "Holding precipitation at +15% isolates the effect of the rain–snow threshold in 1.1.0. Sediment totals use the later gauge dates.",
)
a, b, c, e = axes.ravel()
for ax in axes.ravel():
    style(ax)
a.set_title("Snow water on the hillslopes")
b.set_title("Daily mean flow at the outlet")
c.set_title("Liquid input over the two flood windows")
e.set_title("Export by observed sediment window")
df = dated(root / "black-daily.csv")
w = pd.read_csv(dest / "windows.csv")
sed = pd.read_csv(dest / "sediment.csv")
names = [
    "Gauge",
    "1.0.0 at 0 °C",
    "1.1.0 at 0 °C",
    "1.1.0 at −1 °C",
    "1.1.0 at −1.5 °C",
    "1.1.0 at −2 °C",
]
colors.extend(["#a44a72", "#937026"])
for j, case in enumerate(
    ["obs", "old-ref", "new-ref", "new-t1p115", "new-t15p115", "new-t2p115"]
):
    window = slice("1986-02-10", "1986-03-16")
    if j:
        h = dated(root / "runs/black" / case / "hills.csv").loc[window]
        a.plot(
            h.index, h.snow_water_mm, color=colors[j], lw=2, ls="--" if j == 1 else "-"
        )
        sub = w[(w["case"] == case) & w.start.isin(["1986-02-14", "1986-03-06"])]
        c.bar(
            np.arange(2) + (j - 3) * 0.16,
            sub.liquid_input_mm,
            width=0.14,
            color=colors[j],
        )
    y = df.loc[window, case + "_q" if j else "q"]
    b.plot(
        y.index, y, color=colors[j], label=names[j], lw=2, ls="--" if j == 1 else "-"
    )
    r = sed[(sed.period == "test") & (sed["case"] == (case if j else "old-ref"))].iloc[
        0
    ]
    amounts = [
        r[("" if j else "obs_") + k + "_t"] for k in ["top2", "other", "outside"]
    ]
    e.bar(np.arange(3) + (j - 2.5) * 0.14, amounts, width=0.124, color=colors[j])
for ax, unit in zip(
    axes.ravel(),
    [
        "Snow water equivalent (mm)",
        "Discharge (m³/s)",
        "Liquid water (mm)",
        "Sediment (metric tons)",
    ],
    strict=True,
):
    ax.set_ylabel(unit)
    ax.set_ylim(bottom=0)
for ax in [a, b]:
    ax.xaxis.set_major_locator(dates.DayLocator(interval=6))
    ax.xaxis.set_major_formatter(dates.DateFormatter("%b %d"))
c.set_xticks([0, 1], ["14–20 February", "6–11 March"])
e.set_xticks([0, 1, 2], ["Two largest", "Other 15", "Outside events"])
fig.legend(
    *b.get_legend_handles_labels(),
    loc="upper center",
    bbox_to_anchor=(0.49, 0.89),
    frameon=False,
    ncol=6,
    fontsize=9,
)
fig.text(
    0.078,
    0.032,
    "Hillslope means are area-weighted. The gauge measures suspended sediment. Model totals include coarse material.",
    fontsize=10,
)
save(fig, "blackwood")
