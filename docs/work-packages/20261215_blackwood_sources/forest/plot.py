"""Plot constant event windows to distinguish excess load from flood deficits."""

import sys
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import StrMethodFormatter

root = Path(sys.argv[1])
fig, axes = plt.subplots(2, 1, figsize=(11, 7.4))
fig.subplots_adjust(left=0.094, right=0.969, top=0.795, bottom=0.14, hspace=0.69)
ink = "#173449"
fig.text(
    0.094,
    0.926,
    "Blackwood Creek   /   Forest assignment on five outcrops",
    weight="bold",
    color=ink,
    size=18,
)
fig.text(
    0.094,
    0.88,
    "Outlet sediment per event, metric tonnes    •    January 1986 to September 1992",
    size=11,
    color=ink,
)
for ax, name, title in zip(
    axes,
    ["unmatched", "events"],
    [
        "35 original simulated windows without observed overlap",
        "17 observed windows, including the two large 1986 floods",
    ],
):
    df = pd.read_csv(root / (name + ".csv"), parse_dates=["start"])
    df = (
        df[df.group == "original_dates"]
        if name == "unmatched"
        else df[df.period == "later"]
    )
    s = df.pivot(index="start", columns="case", values="sim_kg") / 1000
    s["USGS"] = df[df.case == "forest"].set_index("start").obs_kg / 1000
    x = list(range(len(s)))
    ax.vlines(x, s.original, s.forest, color="#a7b4bd", lw=2, zorder=1)
    for key, label, marker, color in [
        ("original", "Original bare", "o", "#cd5b22"),
        ("forest", "Assigned forest", "s", "#007978"),
        ("USGS", "USGS suspended load", "_", "#172b40"),
    ]:
        ax.plot(
            x,
            s[key],
            marker,
            ms=11 if key == "USGS" else 5,
            mew=2 if key == "USGS" else 1,
            label=label,
            color=color,
        )
    ax.set_title(title, loc="left", color=ink, size=12, pad=11, weight="bold")
    ax.set_xticks(
        x, [d.strftime("%b %y") for d in s.index], rotation=60, ha="right", fontsize=8
    )
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dbe2e6")
    ax.set_xlim(-0.65, len(s) - 0.35)
    ax.set_ylim(bottom=-s.max().max() * 0.04)
    ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, colors=ink, pad=5)
axes[0].legend(
    ncol=3,
    loc="upper right",
    frameon=False,
    fontsize=9,
    bbox_to_anchor=(1.02, 1.28),
    handletextpad=0.3,
    columnspacing=1,
)
fig.text(
    0.094,
    0.025,
    "Windows are held fixed within each panel. WEPP reports total export. Dates mark the start of each window.",
    size=9,
    color=ink,
)
fig.savefig(root / "windows.png", dpi=160)
