"""Plot the 1986 event windows using the same daily rows as the water audit."""

import sys
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D

report = Path(sys.argv[1])
data = pd.read_csv(report / "days.csv", parse_dates=["date"])
colors = {"observed": "#172b40", "control": "#ce5b23", "cool": "#007f83", "warm": "#8272b1"}
names = ["USGS 10336660", "0 °C reference", "−1 °C threshold", "+1 °C threshold"]
fig, grid = plt.subplots(2, 2, figsize=(11, 7.4), sharex="col", sharey="row")
fig.subplots_adjust(left=0.10, right=0.97, bottom=0.16, top=0.79, wspace=0.11, hspace=0.16)
fig.text(0.1, 0.938, "Blackwood Creek   /   1986 floods", size=19, weight="bold", color="#172b40")
fig.legend(
    [Line2D([], [], color=c, lw=2.3, marker="o", ms=4) for c in colors.values()],
    names,
    loc="upper left",
    bbox_to_anchor=(0.09, 0.916),
    ncol=4,
    frameon=False,
)
for j, (event, title) in enumerate([(22, "13–22 February"), (23, "6–11 March")]):
    grid[0, j].set_title(title, loc="left", weight="bold", pad=10)
    for i, (field, scale, label) in enumerate(
        [
            ("m3", 86400, "Daily mean flow (m³/s)"),
            ("kg", 1000, "Daily sediment (t)"),
        ]
    ):
        ax = grid[i, j]
        for key, color in colors.items():
            source, prefix = ("control", "obs") if key == "observed" else (key, "sim")
            d = data[(data.event == event) & (data.case == source)]
            x = d.date.dt.day
            ax.plot(
                x,
                d[prefix + "_" + field] / scale,
                color=color,
                lw=2,
                marker="o",
                ms=4,
                zorder=5 if key == "observed" else 3,
            )
        ax.set_xticks(x)
        ax.grid(axis="y", color="#dce4eb")
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6)
        if not j:
            ax.set_ylabel(label, labelpad=10)
        if i:
            ax.set_xlabel("Day of month", labelpad=8)
for ax in grid[:, 0]:
    ax.set_ylim(bottom=0)
fig.text(
    0.1,
    0.04,
    "USGS suspended load and WEPP total export. Only the rain–snow threshold varies."
    " Each run starts in January 1980.",
    size=10,
    color="#36566a",
)
fig.savefig(report / "floods.png", dpi=165)
