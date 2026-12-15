"""Seasonal hydrograph and daily means around the largest observed flood."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

q = pd.read_csv("combined.csv", index_col=0, parse_dates=[0]).loc[:"2014-09-30"]
m = q.groupby(q.index.month).mean()
f = q.loc["1996-12-26":"1997-01-07"]
fig, (a, b) = plt.subplots(1, 2, figsize=(12, 5), facecolor="#fbfaf6")
fig.subplots_adjust(left=0.075, right=0.974, bottom=0.14, top=0.72, wspace=0.2)
ink = "#193347"
fig.text(
    0.075,
    0.90,
    "Blackwood Creek   /   Matched daily streamflow",
    color=ink,
    fontsize=19,
    weight="bold",
)
fig.text(
    0.075,
    0.834,
    "USGS 10336660    •    January 1990 through September 2014    •    Discharge in m³/s",
    color=ink,
    fontsize=11,
)
for ax, title in [(a, "Mean flow by calendar month"), (b, "New Year flood, 1996–97")]:
    ax.set_title(title, loc="left", fontsize=12, color=ink, weight="bold", pad=9)
    ax.set_facecolor("#fbfaf6")
    ax.spines[:].set_visible(False)
    ax.grid(axis="y", color="#dadfdf")
    ax.tick_params(length=0, pad=6, colors=ink)
    ax.set_axisbelow(True)
    ax.set_ylim(bottom=0)
for k, label, c, ls in [
    ("jul20", "Tahoe • July 2020", "#8068a1", "--"),
    ("rock25", "Rust • KGE fit", "#cf571c", "-"),
    ("k65M1", "Rust • −1 °C", "#008983", "-"),
    ("obs", "USGS", ink, "-"),
]:
    a.plot(m.index, m[k], lw=2, marker="o", ms=4, color=c, ls=ls, label=label)
    b.plot(f.index, f[k], lw=2, marker="o", ms=4, color=c, ls=ls)
a.set_xticks(range(1, 13), list("JFMAMJJASOND"))
a.set_ylim(0, 3.65)
b.set_ylim(0, 60)
b.xaxis.set_major_locator(mdates.DayLocator(interval=2))
b.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
a.legend(frameon=False, loc="upper right", fontsize=9, labelcolor=ink)
fig.savefig("comparison.png", dpi=130)
