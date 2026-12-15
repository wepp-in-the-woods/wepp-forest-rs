"""Plot diagnostic comparisons from the archived calibration tables."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.ticker import StrMethodFormatter

root = Path(sys.argv[1])
daily = pd.read_csv(root / "daily_scores.csv").query("period == 'test'").set_index("trial")
modes = ["k1_s19", "k0.05512_s10", "k0.1_s50"]
blue, orange, green = "#41679e", "#bd572b", "#00756c"
colors = [blue, green, orange]
ink = "#132f43"
gray = "#526575"
names = ["Current", "Joint fit", "Event fit"]
labels = ["Current   ·   19 Pa", "Joint fit   ·   10 Pa", "Event fit   ·   50 Pa"]
marks = ["o", "s", "^"]
plt.rcParams.update(
    {
        "font.size": 10,
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": gray,
        "ytick.color": gray,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#b6c6cc",
        "xtick.major.size": 0,
        "ytick.major.size": 0,
    }
)


def heading(fig, title, note):
    fig.text(0.035, 0.933, title, weight="bold", fontsize=17)
    fig.text(0.035, 0.875, note, color=gray, fontsize=11)


def bars(ax, title, mass, groups, centers):
    ax.set_title(title, loc="left", pad=15, weight="bold")
    top = 0
    for i, values in enumerate(mass):
        row = ax.barh(
            centers + 0.21 * (i - (len(mass) - 1) / 2),
            values,
            height=0.17,
            color=[ink, *colors, "#acbac2"][i],
        )
        ax.bar_label(row, labels=[f"{v:,.0f}" for v in values], padding=4, fontsize=9)
        top = max(top, *values)
    ax.set_xlim(0, 1.26 * top)
    ax.set_yticks(centers, groups)
    ax.set_ylim(centers[-1] + 0.57, -0.57)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#dce5e7")
    ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))


fig, (ax, bx) = plt.subplots(1, 2, figsize=(12.6, 6), gridspec_kw={"width_ratios": [1, 1.12]})
fig.subplots_adjust(left=0.078, right=0.96, bottom=0.21, top=0.74, wspace=0.44)
heading(
    fig,
    "Blackwood Creek   /   Fitting channel sediment",
    "Validation from January 1986 to September 1992    •    Daily routing with unchanged water and hillslope inputs",
)
ax.set_title("31 uniform settings on the original widths", loc="left", pad=15, weight="bold")
ax.axvspan(0.5, 1.5, color="#e4f3ea")
ax.axvline(1, linewidth=1, color="#6aa287")
ax.set_xscale("log")
ax.set_xlim(0.09, 31)
ax.set_xticks(
    [0.1, 0.25, 0.5, 1, 1.5, 3, 6, 12, 25], ["0.1", "0.25", "0.5", "1", "1.5", "3", "6", "12", "25"]
)
ax.minorticks_off()
ax.set_yticks(np.arange(3, 10))
ax.set_ylim(2.47, 9.6)
ax.grid(axis="y", color="#dce5e7")
ax.set_axisbelow(True)
ax.set_xlabel("No-runoff days outside events  ·  simulated ÷ observed", labelpad=10)
ax.set_ylabel("Events within ±50%  (out of 17)", labelpad=8)
ax.scatter(
    daily.slow_kg / daily.slow_obs_kg, daily.hits, s=47, facecolors="none", edgecolors="#81939e"
)
ax.text(0.105, 2.78, "K = 0 falls off scale at 5 hits", fontsize=8, color=gray)
for i, key in enumerate(modes):
    t = daily.loc[key]
    x = t.slow_kg / t.slow_obs_kg
    ax.scatter(x, t.hits, c=colors[i], s=80, marker=marks[i], zorder=4)
    ax.annotate(
        names[i],
        (x, t.hits),
        xytext=(0, 12),
        textcoords="offset points",
        ha="center",
        color=colors[i],
        weight="bold",
    )
keys = ["top2", "other", "slow"]
bars(
    bx,
    "Outlet sediment (tonnes)",
    [[daily.loc[modes[0], k + "_obs_kg"] / 1000 for k in keys]]
    + [[daily.loc[t, k + "_kg"] / 1000 for k in keys] for t in modes],
    ["Two largest\nfloods", "Other 15\nevents", "No-runoff days\noutside events"],
    np.arange(3) * 1.16,
)
bx.set_xlabel("No-runoff days have no hillslope surface runoff", labelpad=10)
legend = [Line2D([], [], color=ink, lw=7, label="USGS suspended load")]
for color, label, mark in zip(colors, labels, marks):
    legend.append(Line2D([], [], linestyle="", marker=mark, color=color, markersize=8, label=label))
fig.legend(handles=legend, loc="lower center", bbox_to_anchor=(0.5, 0.02), ncol=4, frameon=False)
fig.savefig(root / "calibration.png", dpi=150)

a = (
    pd.read_csv(root / "removal.csv")
    .query("period=='test' and trial=='k0.05512_s10'")
    .set_index("group")
)
hills = pd.read_csv(root / "hills.csv")
sites = hills[hills.cover == "bare"].sort_values("test_outside_kg", ascending=False)
summary = (
    pd.read_csv(root / "supply.csv")
    .query("period=='test' and window=='outside'")
    .set_index("group")
)
fig, (ax, bx) = plt.subplots(1, 2, figsize=(12.4, 5.6), gridspec_kw={"width_ratios": [0.87, 1.1]})
fig.subplots_adjust(left=0.115, right=0.965, wspace=0.5, top=0.74, bottom=0.20)
heading(
    fig,
    "Blackwood Creek   /   Five bare hillslopes",
    "Source diagnostic with the daily joint fit    •    Only the sediment supplied by the five hillslopes was removed",
)
ax.set_title("Hillslope inputs outside events (tonnes)", loc="left", pad=15, weight="bold")
values = [
    *(sites.test_outside_kg / 1000),
    (summary.loc["all", "hills_kg"] - summary.loc["bare", "hills_kg"]) / 1000,
]
bars1 = ax.barh(np.arange(6), values, height=0.59, color=[orange] * 5 + ["#8b9da9"])
ax.set_yticks(np.arange(6), [*["H" + str(n) for n in sites.hill], "Other 581"])
ax.invert_yaxis()
ax.bar_label(bars1, labels=[f"{v:,.0f}" for v in values], padding=5)
ax.set_xlim(0, max(values) * 1.18)
ax.set_axisbelow(True)
ax.grid(axis="x", color="#dce5e7")
ax.set_xlabel("Five hillslopes supplied 76.6% of this mass", labelpad=9)
gx = ["two largest", "other events", "outside"]
bars(
    bx,
    "Outlet sediment (tonnes)",
    [a.loc[gx, k].values / 1000 for k in ["obs_kg", "initial_kg", "remaining_kg"]],
    ["Two largest\nfloods", "Other 15\nevents", "Outside\nevents"],
    np.arange(3),
)
bx.set_xlabel("Validation from January 1986 to September 1992", labelpad=9)
fig.legend(
    handles=[
        Line2D([], [], lw=7, color=c, label=n)
        for c, n in [
            (ink, "USGS suspended load"),
            (blue, "Joint fit, all hills"),
            (green, "Same fit, five loads removed"),
        ]
    ],
    loc="lower center",
    bbox_to_anchor=(0.5, 0.01),
    ncol=3,
    frameon=False,
)
fig.savefig(root / "sources.png", dpi=150)

# Show the envelope separately for each observed window. Its extremes need
# not occur in the same trial. Keep the zero-detachment control visible.
span = (
    pd.read_csv(root / "ranges.csv", parse_dates=["start"])
    .query("period == 'test'")
    .set_index("event")
)
fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 8), gridspec_kw={"width_ratios": [1, 4.6]})
fig.subplots_adjust(left=0.135, right=0.95, bottom=0.14, top=0.79, wspace=0.14)
heading(
    fig,
    "Blackwood Creek   /   Which events respond to channel calibration?",
    "Validation by event start date    •    Each gray line spans the tested settings for that event, including zero channel erodibility.",
)
y = np.arange(len(span))
ax.set_title("Water volume", weight="bold", loc="left", pad=14)
ax.barh(y, span.archived_m3 / span.observed_m3, height=0.5, color="#8396a5")
ax.set_yticks(y, span.start.dt.strftime("%d %b %Y"))
ax.set_xlim(0, 1.12)
ax.set_xticks([0, 0.5, 1])
ax.axvline(1, color="#43645e", lw=1)
ax.set_xlabel("Modeled ÷ observed", labelpad=9)
bx.set_title("Outlet sediment load", weight="bold", loc="left", pad=14)
bx.set_xlim(-0.05, 7.2)
bx.set_xticks(
    [0, 0.5, 1, 1.5, 2, 3, 4, 5, 6, 7], ["0", "0.5", "1", "1.5", "2", "3", "4", "5", "6", "7"]
)
bx.axvspan(0.5, 1.5, color="#e4f3ea", label="Within ±50%")
bx.axvline(1, color="#6aa287", lw=1)
bx.set_xlabel("Modeled total export ÷ observed suspended load", labelpad=9)
bx.set_yticks([])
for axis in [ax, bx]:
    axis.set_ylim(len(y) - 0.45, -0.65)
    axis.set_axisbelow(True)
    axis.grid(axis="x", color="#dce5e7")
bx.hlines(y, span.min_ratio, span.max_ratio, lw=3, color="#9faeba", label="Tested range")
for ix, mode in enumerate(["daily", "hourly"]):
    rows = pd.read_csv(root / f"{mode}_events.csv").query("period == 'test'")
    for i, t in enumerate(modes[:2]):
        ratio = rows[rows.trial == t].set_index("event").loc[span.index, "ratio"]
        bx.scatter(
            ratio,
            y + (-0.13 if ix == 0 else 0.13),
            s=32,
            marker=marks[i],
            edgecolors=colors[i],
            facecolors=colors[i] if ix == 0 else "white",
            zorder=3,
            label=names[i] + " · " + mode,
        )
for i, row in enumerate(span.itertuples()):
    if not row.hits:
        text = (
            f"At most {row.max_ratio:.0%}"
            if row.max_ratio < 0.5
            else f"At least {row.min_ratio:.0%}"
        )
        x = 1.68 if row.max_ratio < 0.5 else 2.04
        bx.text(x, i, text, va="center", fontsize=9, color=orange, weight="bold")
fig.legend(
    loc="lower center", bbox_to_anchor=(0.5, 0.015), ncol=6, frameon=False, columnspacing=1.1
)
fig.savefig(root / "events.png", dpi=140)
