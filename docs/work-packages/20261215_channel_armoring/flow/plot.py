"""Draw event-level Blackwood plots. Each symbol represents one window."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import numpy as np
import pandas as pd
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

w = Path(sys.argv[1])
e = pd.read_csv(w / "events.csv", parse_dates=["start", "end"])
e = e[e.period == "test"]
observed = e[e.group == "observed"]
unmatched = e[e.group == "unmatched"]
matched = e[e.group == "matched"]
ink = "#173451"
grey = "#48627b"
teal = "#007773"
ochre = "#be4b15"
purple = "#744998"
grid = "#dfe7ed"
plt.rcParams.update(
    {
        "font.size": 10,
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": grey,
        "ytick.color": grey,
        "axes.spines.top": False,
        "axes.spines.left": False,
        "axes.spines.right": False,
        "axes.spines.bottom": False,
        "axes.axisbelow": True,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "font.family": "DejaVu Sans",
    }
)


def head(f, h, s):
    f.text(0.055, 0.942, h, fontsize=19, weight="bold")
    f.text(0.055, 0.902, s, fontsize=11, color=grey)


def save(f, stem):
    f.savefig(w / (stem + ".png"), dpi=185)
    plt.close(f)


f, axs = plt.subplots(2, 2, figsize=(12.5, 8.4))
f.subplots_adjust(
    left=0.126, right=0.966, top=0.80, bottom=0.16, hspace=0.52, wspace=0.35
)
head(
    f,
    "Blackwood Creek   /   Do high flows distinguish sediment events?",
    "January 1986 – September 1992    •    One point per event. Thick bars span the middle 50%. Labels give medians.",
)
for ax, (col, title, units) in zip(
    axs.flat,
    [
        ("gauge_mean_m3_s", "Gauge mean discharge", "m³/s"),
        ("mean_m3_s", "Simulated mean discharge", "m³/s"),
        ("peak_m3_s", "Simulated maximum peak flow", "m³/s"),
        ("peak_ratio", "Simulated peak ÷ mean on peak day", "Ratio"),
    ],
):
    ax.set_title(title, loc="left", fontsize=13, weight="bold", pad=11, color=ink)
    ax.grid(axis="x", color=grid)
    ax.set_yticks([2, 1, 0], ["Observed (17)", "Unmatched (8)", "Matched (7)"])
    ax.set_ylim(-0.55, 2.58)
    ax.set_xlabel(units)
    for y, frame, c, mark in [
        (2, observed, teal, "o"),
        (1, unmatched, ochre, "D"),
        (0, matched, purple, "s"),
    ]:
        v = np.sort(frame[col].values)
        q1, mid, q3 = np.percentile(v, [25, 50, 75])
        ax.plot([q1, q3], [y - 0.22] * 2, color=c, lw=5, solid_capstyle="round")
        ax.plot([mid] * 2, [y - 0.315, y - 0.125], color=ink, lw=2)
        ax.text(
            q3 + (0.025 * (e[col].max())),
            y - 0.22,
            f"{mid:.2f}",
            va="center",
            fontsize=10,
            weight="bold",
            color=c,
        )
        ax.scatter(
            v,
            y + 0.105 + 0.09 * ((np.arange(len(v)) % 3) - 1),
            s=41,
            c=c,
            edgecolors="white",
            linewidth=0.65,
            marker=mark,
            zorder=3,
        )
    ax.set_xlim(
        -0.012 * ax.get_xlim()[1],
        max(
            ax.get_xlim()[1],
            19.8 if col == "peak_m3_s" else 0,
        ),
    )
f.text(
    0.055,
    0.073,
    "Observed windows use gauge sediment dates. Unmatched and matched windows use simulated sediment dates with no overlap or some overlap",
    fontsize=10,
)
f.text(
    0.055,
    0.045,
    "with observed windows. Matched windows can include long periods outside the observed event. The gauge record contains daily means only.",
    fontsize=10,
)
save(f, "flow")
f, ax = plt.subplots(figsize=(12, 9.1))
f.subplots_adjust(left=0.166, right=0.724, top=0.797, bottom=0.139)
head(
    f,
    "Blackwood Creek   /   How much Yalin capacity was used?",
    "17 observed sediment events    •    January 1986 – September 1992    •    Outlet mass summed over the same days",
)
y = np.arange(len(observed))
ax.set_xscale("log")
ax.set_xlim(2, 200000)
ax.set_ylim(16.7, -0.7)
ax.set_yticks(y, observed.start.dt.strftime("%d %b %Y"))
ax.set_xticks(
    [10, 100, 1000, 10000, 100000], ["10", "100", "1,000", "10,000", "100,000"]
)
ax.minorticks_off()
ax.set_xlabel("Event sediment mass (tonnes, logarithmic scale)", labelpad=10)
ax.grid(axis="x", color=grid)
ax.hlines(y, 2, 200000, color="#ebeff2", lw=1.1)
ax.hlines(y, observed.export_t, observed.capacity_t, color="#adc4d0", lw=1.7)
for c, k, s, m in [
    (teal, "export_t", "Simulated export", "o"),
    (ochre, "measured_t", "Gauge suspended load", "D"),
    (ink, "capacity_t", "Yalin capacity", "|"),
]:
    ax.scatter(
        observed[k],
        y + {"o": -0.095, "D": 0.095, "|": 0}[m],
        c=c,
        marker=m,
        s=60 if m != "|" else 160,
        lw=2.6 if m == "|" else 0.8,
        edgecolors="white" if m != "|" else None,
        label=s,
        zorder=4,
    )
ax.legend(
    loc="lower left",
    bbox_to_anchor=(-0.02, 1.025),
    ncol=3,
    frameon=False,
    fontsize=10.5,
)
for x, title, col, fmt, c in [
    (1.125, "Export (t)", "export_t", ",.1f", teal),
    (1.325, "Capacity (t)", "capacity_t", ",.0f", ink),
    (1.465, "Used", "used_pct", ".2f", grey),
]:
    ax.text(
        x,
        -1.24,
        title,
        transform=ax.get_yaxis_transform(),
        weight="bold",
        ha="right",
        color=c,
    )
    for j, v in enumerate(observed[col]):
        ax.text(
            x,
            j,
            format(v, fmt) + ("%" if col == "used_pct" else ""),
            transform=ax.get_yaxis_transform(),
            ha="right",
            va="center",
            color=c,
        )
f.text(
    0.055,
    0.048,
    "Capacity sums the five class rates at the outlet over the solver’s effective durations. Used = simulated export ÷ modeled capacity.",
    fontsize=10,
    color=grey,
)
save(f, "capacity")
f, (a, b) = plt.subplots(1, 2, figsize=(12, 6.9))
f.subplots_adjust(left=0.085, right=0.966, top=0.765, bottom=0.2, wspace=0.255)
head(
    f,
    "Blackwood Creek   /   Peak shape and sediment sources",
    "1986–92   •   Each point represents one observed or unmatched event. The ratio uses the simulated mean discharge on the peak day.",
)
for ax, title in [
    (a, "Peak versus daily mean"),
    (b, "Hillslope contribution versus peak ratio"),
]:
    ax.grid(color=grid)
    ax.set_title(title, fontsize=12.5, weight="bold", loc="left", pad=13, color=ink)
for frame, c, m in [(observed, teal, "o"), (unmatched, ochre, "D")]:
    a.scatter(
        frame.peak_day_mean_m3_s,
        frame.peak_m3_s,
        s=59,
        color=c,
        marker=m,
        edgecolors="white",
        lw=0.8,
        zorder=4,
    )
    b.scatter(
        frame.peak_ratio,
        100 * frame.hill_share,
        s=59,
        color=c,
        marker=m,
        edgecolors="white",
        lw=0.8,
        zorder=4,
    )
a.set(
    xlim=(0, 9.5),
    ylim=(0, 14.1),
    xlabel="Simulated mean on peak day (m³/s)",
    ylabel="Simulated peak (m³/s)",
)
b.set(
    xlim=(0.7, 7.75),
    ylim=(-4, 105),
    xlabel="Peak ÷ mean on peak day",
    ylabel="Hillslope input / outlet export (%)",
)
for ratio in [1, 2, 4]:
    x = min(9.5, 14.1 / ratio)
    a.plot([0, x], [0, x * ratio], color="#9caeba", linestyle="--", lw=1.2)
    a.text(x - 0.17, x * ratio - 0.6, f"{ratio}×", ha="right", color=grey)
for name, label, dx, dy in [
    ("O33", "Mar 1991", -8, 10),
    ("S26", "May–Jun 1991", 12, 5),
    ("S21", "Oct 1989", -3, -17),
]:
    v = e[e.id == name].iloc[0]
    b.annotate(
        label,
        (v.peak_ratio, 100 * v.hill_share),
        xytext=(dx, dy),
        textcoords="offset points",
        ha="right" if dx < 0 else "left",
        fontsize=9.5,
        color=teal if name.startswith("O") else ochre,
    )
f.legend(
    [
        Line2D([], [], linestyle="none", marker=m, color=c, markersize=8)
        for c, m in [(teal, "o"), (ochre, "D")]
    ],
    ["Observed sediment windows (17)", "Unmatched simulations (8)"],
    loc="lower center",
    bbox_to_anchor=(0.5, 0.037),
    ncol=2,
    frameon=False,
    fontsize=11,
)
save(f, "peaks")
