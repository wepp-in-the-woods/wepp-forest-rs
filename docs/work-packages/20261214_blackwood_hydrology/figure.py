"""Plot daily means for the largest validation season and complete monthly means."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

path = Path(sys.argv[1])
d = pd.read_csv(path / "daily.csv", parse_dates=["date"], index_col=0)
fig = plt.figure(figsize=(12, 7.4), facecolor="#fbfaf6")
gs = fig.add_gridspec(
    2, 2, left=0.073, right=0.972, bottom=0.107, top=0.79, hspace=0.53, wspace=0.19
)
full = fig.add_subplot(gs[0, :])
storm = fig.add_subplot(gs[1, 0])
spring = fig.add_subplot(gs[1, 1])
ink = "#173349"
fig.text(
    0.073,
    0.934,
    "Blackwood Creek   /   Streamflow validation",
    weight="bold",
    color=ink,
    fontsize=20,
)
fig.text(
    0.073,
    0.887,
    "USGS 10336660     •     1986–92     •     All simulations use 19 Pa channel critical shear",
    fontsize=11,
    color="#445969",
)
lines = [
    ("control_q", "Original", "#9096a4", "--"),
    ("rock25_q", "KGE fit", "#cc5218", "-"),
    ("k65M1_q", "NSE fit (−1 °C)", "#008580", "-"),
    ("obs_q", "USGS", "#142e48", "-"),
]
for ax, title in [
    (full, "Monthly mean discharge"),
    (storm, "March 1986 flood   /   Daily means"),
    (spring, "Spring 1986 snowmelt   /   Daily means"),
]:
    ax.set_facecolor("#fbfaf6")
    ax.spines[:].set_visible(False)
    ax.set_title(title, loc="left", color=ink, fontsize=12, weight="bold", pad=11)
    ax.set_ylabel("m³/s", rotation=0, labelpad=17, color=ink)
    ax.grid(axis="y", color="#d9dfdf", lw=0.7)
    ax.set_axisbelow(True)
    ax.tick_params(axis="both", colors=ink, length=0, pad=6, labelsize=9)
    for key, label, color, ls in lines:
        if ax is full:
            series = d[key].loc["1986-01-01":"1992-08-31"].resample("MS").mean()
        elif ax is storm:
            series = d[key].loc["1986-03-02":"1986-03-15"]
        else:
            series = d[key].loc["1986-04-01":"1986-07-31"]
        ax.plot(
            series.index,
            series,
            color=color,
            ls=ls,
            lw=1.9 if key != "control_q" else 1.65,
            label=label,
            marker="o" if ax is storm else None,
            ms=4,
        )
    ax.margins(x=0.01)
    ax.set_ylim(bottom=0)
full.xaxis.set_major_locator(mdates.YearLocator())
full.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
storm.xaxis.set_major_locator(mdates.DayLocator(interval=2))
storm.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
spring.xaxis.set_major_locator(mdates.MonthLocator())
spring.xaxis.set_major_formatter(mdates.DateFormatter("%b"))
storm.set_ylim(0, 30)
storm.annotate(
    "26.1 m³/s",
    xy=(pd.Timestamp("1986-03-08"), 26.05),
    xytext=(10, -2),
    textcoords="offset points",
    color=ink,
    fontsize=10,
)
handles, labels = full.get_legend_handles_labels()
fig.legend(
    handles[::-1],
    labels[::-1],
    loc="upper right",
    bbox_to_anchor=(0.985, 0.863),
    ncol=4,
    frameon=False,
    labelcolor=ink,
    fontsize=10,
)
fig.text(
    0.073,
    0.028,
    "The KGE fit improves yield but misses the March flood. Lowering the rain–snow threshold moves more water into winter flows.",
    color=ink,
    fontsize=10,
)
fig.savefig(path / "hydrographs.png", dpi=155)
