"""Plot positive-peak distributions, paired annual extremes and the timing check."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd

work = Path(sys.argv[1])
report = work / "report"
p = pd.read_pickle(work / "paired.pkl")
a = pd.read_csv(report / "annual.csv")
m = a.groupby("id")[["april", "forest", "rust"]].max()
h = pd.read_csv(report / "hourly42.csv")
ink = "#172e46"
orange = "#c54e23"
teal = "#007971"
purple = "#69489c"
gray = "#607285"
plt.rcParams.update(
    {
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#c1ced7",
        "font.size": 10,
        "axes.titleweight": "bold",
        "axes.titlesize": 12,
    }
)


def clean(ax):
    ax.set_axisbelow(True)
    ax.tick_params(which="both", length=0, pad=5)
    ax.grid(which="major", color="#dfe6eb", lw=0.7)
    ax.xaxis.set_major_formatter(mt.FormatStrFormatter("%g"))
    ax.yaxis.set_major_formatter(mt.FormatStrFormatter("%g"))


def header(f, title, sub):
    f.text(0.055, 0.935, title, fontsize=19, weight="bold")
    f.text(0.055, 0.89, sub, fontsize=11, color=gray)


def curve(ax, t, labels=True, which=("april", "rust")):
    # Draw the empirical quantiles including the observed maximum.
    freq = np.geomspace(1, 1 / len(t), 700)
    for model, color, label in zip(
        which, [orange, teal], ["wepp_260430", "Current Rust"], strict=True
    ):
        ax.plot(
            freq * 100,
            np.quantile(t[model], 1 - freq + 1 / len(t), method="inverted_cdf"),
            c=color,
            lw=2.3,
            label=label,
        )
    ax.set_xscale("log")
    ax.invert_xaxis()
    ax.set_yscale("log")
    ax.set_xticks([50, 10, 1, 0.1, 0.01])
    ax.set_xlim(50, 0.01)
    ax.set_xlabel("Share of days at or above the peak (%)")
    if labels:
        ax.set_ylabel("Hillslope peak (mm/h)")
    clean(ax)


fig, axs = plt.subplots(2, 2, figsize=(11.5, 8.6))
fig.subplots_adjust(
    left=0.095, right=0.965, bottom=0.122, top=0.79, wspace=0.26, hspace=0.58
)
header(
    fig,
    "The biggest hillslope peaks fell most",
    "Disturbed matrix  /  60 distinct slopes  /  McKenzie climate, 2000–2099  /  Simulated peak rates",
)
ax, b, c, d = axs.ravel()
curve(ax, p)
ax.set_title("A   Same 121,730 wet slope-days", loc="left", pad=11)
ax.set_yticks([1, 3, 10, 30, 100, 300])
ax.set_ylim(0.7, 360)
ax.legend(frameon=False, loc="upper left")
for j, (name, sub) in enumerate(
    [("Return only", "return"), ("Storm only", "storm"), ("Both sources", "mixed")]
):
    z = p[p.group == sub]
    y = 2 - j
    for k, (perc, yy) in enumerate([(0.5, y + 0.13), (0.99, y - 0.13)]):
        old, new = z[["april", "rust"]].quantile(perc)
        b.plot([old, new], [yy, yy], c="#9cacb5", lw=2)
        for val, color in [(old, orange), (new, teal)]:
            b.scatter(
                val,
                yy,
                s=40,
                facecolor=color if k == 0 else "white",
                edgecolor=color,
                lw=1.7,
                zorder=4,
            )
    b.text(0.44, y + 0.24, name, weight="bold", fontsize=9)
b.set(
    xscale="log",
    xlim=(0.4, 300),
    ylim=(-0.36, 2.73),
    yticks=[],
    xticks=[0.5, 1, 3, 10, 30, 100, 250],
    xlabel="Hillslope peak (mm/h)",
)
b.set_title("B   By current runoff source", loc="left", pad=11)
b.text(
    0.02,
    0.931,
    "Filled = median      Open = 99th percentile",
    transform=b.transAxes,
    color=gray,
    fontsize=9,
)
clean(b)
for panel, table, title in [
    (c, a, "C   Annual maxima, 6,000 slope-years"),
    (d, m, "D   Largest peak on each of 60 slopes"),
]:
    if panel is c:
        for col, color in [("april", orange), ("rust", teal)]:
            x = np.sort(table[col])
            panel.plot(x, 100 * np.arange(1, len(x) + 1) / len(x), lw=2.4, c=color)
        panel.set(
            xscale="log",
            xlim=(0.1, 650),
            ylim=(0, 101),
            xticks=[0.1, 1, 10, 100, 500],
            ylabel="Cumulative share (%)",
            xlabel="Annual maximum (mm/h)",
        )
    else:
        panel.plot([0, 570], [0, 570], ls="--", color=gray, lw=1)
        panel.scatter(
            table.april,
            table.rust,
            s=26,
            color=teal,
            alpha=0.8,
            edgecolor="white",
            lw=0.4,
        )
        panel.set(
            xlim=(0, 570),
            ylim=(0, 165),
            ylabel="Current Rust (mm/h)",
            xlabel="wepp_260430 (mm/h)",
        )
        panel.text(180, 139, "59 of 60 maxima decreased", fontsize=10, weight="bold")
        panel.text(
            68, 115, "Equal peaks", color=gray, rotation=49, fontsize=9, ha="center"
        )
    panel.set_title(title, loc="left", pad=11)
    clean(panel)
fig.text(
    0.055,
    0.034,
    "A and B include positive peaks in both runs. C and D use every day. The current Forest and Rust daily peaks differ by at most 0.0011 mm/h.",
    fontsize=9,
    color=gray,
)
fig.savefig(report / "peak_distribution.png", dpi=165)

fig, axs = plt.subplots(1, 3, figsize=(12, 5.1))
fig.subplots_adjust(left=0.07, right=0.978, bottom=0.235, top=0.738, wspace=0.17)
header(
    fig,
    "Mixed runoff drives the shift in the upper tail",
    "Each dot is one slope-day with positive peaks in both runs. Source groups use the current Rust water balance.",
)
for ax, (group, label) in zip(
    axs,
    [
        ("storm", "Storm only"),
        ("return", "Soil return only"),
        ("mixed", "Storm and soil return"),
    ],
    strict=True,
):
    z = p[p.group == group]
    ax.set(
        xscale="log",
        yscale="log",
        xlim=(0.09, 800),
        ylim=(0.09, 800),
        xticks=[0.1, 1, 10, 100],
        yticks=[0.1, 1, 10, 100],
    )
    ax.plot([0.09, 800], [0.09, 800], color=ink, lw=1, ls="--")
    ax.scatter(
        z.april,
        z.rust,
        s=6,
        alpha=0.25 if group != "return" else 0.07,
        c=teal if group != "mixed" else orange,
        edgecolor="none",
    )
    clean(ax)
    ax.set_title(label, loc="left", pad=19)
    ax.text(0, 1.02, f"{len(z):,} days", transform=ax.transAxes, color=gray)
    ax.set_xlabel("wepp_260430 (mm/h)")
    if group == "storm":
        ax.set_ylabel("Current Rust (mm/h)")
    else:
        ax.set_yticklabels([])
    ax.set_aspect("equal")
    print(group, z[["april", "rust"]].min().to_dict())
fig.text(
    0.055,
    0.066,
    "Dashed line marks equal peak rates. Points below the line have smaller current peaks. Both axes are logarithmic.",
    fontsize=10,
    color=gray,
)
fig.savefig(report / "paired_peaks.png", dpi=165)

fig, axes = plt.subplots(2, 1, figsize=(10.5, 7.2), sharex=True)
fig.subplots_adjust(left=0.10, right=0.966, bottom=0.16, top=0.77, hspace=0.28)
header(
    fig,
    "One storm, three ways to time soil water input",
    "Hill 42  /  Low-severity sandy-loam forest  /  12 April 2065  /  114.29 mm supplied to the soil in every trial",
)
for ax, field, title in zip(
    axes,
    ["input_mm", "return_mm"],
    ["Water supplied to the soil", "Water returning to the surface"],
    strict=True,
):
    for key, color, label, ls in [
        ("uniform", teal, "Current 24-hour spread", "-"),
        ("early", orange, "Storm starts in hour 1", "-"),
        ("late", purple, "Storm starts in hour 12", "--"),
    ]:
        z = h[h.schedule == key]
        ax.stairs(
            z[field],
            np.arange(25) + 0.5,
            baseline=None,
            color=color,
            lw=2.2,
            ls=ls,
            label=label,
        )
    ax.set(ylim=(0, 21.5), xlim=(0.5, 24.5), ylabel="mm per hour")
    ax.set_title(title, loc="left", pad=8)
    ax.set_xticks(range(1, 25))
    clean(ax)
axes[0].legend(loc="lower center", bbox_to_anchor=(0.5, 1.14), frameon=False, ncol=3)
axes[1].set_xlabel("Hour of simulation day")
axes[1].text(5.7, 17.5, "Peak return rises\nfrom 5.09 to 19.04 mm/h.", weight="bold")
fig.text(
    0.06,
    0.044,
    "Return flow only. The two timing trials start from the same soil state and follow the modeled infiltration profile. Storm start time is unknown.",
    fontsize=9,
    color=gray,
)
fig.savefig(report / "hourly_return.png", dpi=165)

eligible = p[(p.mixed_branch == 1) & p.early_peak.notna()]
fig, axes = plt.subplots(1, 2, figsize=(11, 5.5))
fig.subplots_adjust(left=0.09, right=0.97, top=0.735, bottom=0.21, wspace=0.25)
header(
    fig,
    "Spreading soil input across 24 hours lowers most peaks",
    "Return component only  /  Same initial soil water and daily input  /  Early and late storm schedules",
)
for ax, (group, label) in zip(
    axes,
    [("return", "Soil return only"), ("mixed", "Storm and soil return")],
    strict=True,
):
    z = eligible[eligible.group == group]
    q = np.linspace(0.01, 1, 1000)
    for col, color, name, style in [
        ("peak_return", teal, "Current 24-hour spread", "-"),
        ("early_peak", orange, "Early storm", "-"),
        ("late_peak", purple, "Late storm", "--"),
    ]:
        ax.plot(q * 100, z[col].quantile(q), lw=2.2, ls=style, color=color, label=name)
    ax.set(xlim=(0, 100), ylim=(0, 30), xlabel="Percentile of hourly return peak")
    ax.set_title(f"{label}   ·   {len(z):,} days", pad=10, loc="left")
    clean(ax)
axes[0].set_ylabel("Peak soil return (mm/h)")
axes[1].legend(loc="upper left", frameon=False)
fig.text(
    0.055,
    0.055,
    "Each trial changes one day, then discards the resulting soil state. Curves show modeled sensitivity on eligible days without melt.",
    size=9,
    color=gray,
)
fig.savefig(report / "timing_distribution.png", dpi=165)
