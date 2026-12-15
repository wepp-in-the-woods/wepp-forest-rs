"""Draw validation ratios and account for every day of validation."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import StrMethodFormatter
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
events = pd.read_csv(root / "events.csv").query("period == 'test'")
partition = pd.read_csv(root / "partition.csv")
scores = pd.read_csv(root / "scores.csv").query("period == 'test'").set_index("mode")
ink = "#1b3548"
muted = "#526775"
modes = ["daily", "runoff", "hourly"]
colors = ["#596c9d", "#cd671c", "#00796d"]
labels = ["Daily", "Interval by runoff", "Interval by HBP sediment"]
markers = ["o", "^", "s"]
plt.rcParams.update({"font.size": 10, "text.color": ink, "axes.labelcolor": ink,
                     "xtick.color": muted, "ytick.color": muted, "axes.spines.top": False,
                     "axes.spines.left": False, "axes.spines.right": False,
                     "axes.edgecolor": "#adbbc3", "xtick.major.size": 0, "ytick.major.size": 0})
fig, (ax, bx) = plt.subplots(1, 2, figsize=(12, 7), gridspec_kw={"width_ratios":[1.14, 1]})
fig.subplots_adjust(left=.11, right=.955, top=.79, bottom=.16, wspace=.38)
fig.text(.033, .937, "Blackwood Creek  /  Sediment export", fontsize=19, weight="bold")
fig.text(.033, .891, "1 Jan 1986 – 29 Sep 1992     •     Same routed water and channel parameters in all three simulations", color=muted, fontsize=11)
ax.set_title("Outlet load ÷ observed load", loc="left", weight="bold", pad=16)
ax.set_xscale("log")
ax.axvspan(.5, 1.5, color="#e1f1e6")
ax.axvline(1, color="#77a285", lw=1.1)
y = np.arange(len(events))
ax.set_yticks(y, events.start)
ax.set_ylim(len(events)-.4, -.6)
ticks = [.05, .1, .25, .5, 1, 1.5, 3, 6]
ax.set_xlim(min(.05, .85*events.filter(like="_ratio").min().min()),
            max(6.2, 1.1*events.filter(like="_ratio").max().max()))
ax.set_xticks(ticks, [f"{t:g}×" for t in ticks])
ax.minorticks_off()
ax.hlines(y, *ax.get_xlim(), colors="#e1e6e9", lw=.7, zorder=0)
legend = []
for i, mode in enumerate(modes):
    ax.scatter(events[mode+"_ratio"], y + .23*(i-1), color=colors[i], marker=markers[i],
               s=24, edgecolors="white", linewidths=.45, zorder=3)
    legend.append(Line2D([], [], linestyle="", marker=markers[i], color=colors[i], markersize=7,
                         label=f"{labels[i]}   {scores.loc[mode, 'hits']:.0f}/17"))
ax.set_xlabel("Event start dates at left   •   Shading marks ±50%", labelpad=10)
bx.set_title("Load across all 2,464 days (tonnes)", loc="left", weight="bold", pad=16)
centers = np.arange(3)*1.35
peak = 0
for i, mode in enumerate(["obs", *modes]):
    mass = partition[mode+"_kg"]/1000
    values = [mass[0], mass[1], mass.iloc[2:].sum()]
    bars = bx.barh(centers + .24*(i-1.5), values, height=.19,
                   color=([ink]+colors)[i])
    peak = max(peak, *values)
    bx.bar_label(bars, labels=[f"{v:,.0f}" for v in values], padding=4, fontsize=9)
bx.set_xlim(0, peak*1.21)
bx.set_yticks(centers, ["Two largest\nfloods", "Other 15\nevents", "Outside\nevents"])
bx.set_ylim(centers[-1]+.64, -.64)
bx.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
bx.set_axisbelow(True)
bx.grid(axis="x", color="#e1e6e9", lw=.7)
bx.set_xlabel("USGS suspended load and WEPP total export", labelpad=10)
legend.insert(0, Line2D([], [], color=ink, lw=7, label="USGS 10336660"))
fig.legend(handles=legend, frameon=False, loc="lower center", bbox_to_anchor=(.5,.016),
           ncol=4, columnspacing=2.1, handlelength=1.1)
fig.savefig(root / "validation.png", dpi=160)

# The largest step discrepancy is selected by mass, before rounding.
day = pd.read_csv(root / "pulse.csv")
date = day.date.iloc[0]
edges = np.r_[0, day.end_s.values / 3600]
fig, (flow, load) = plt.subplots(2, 1, sharex=True, figsize=(10, 5.6), height_ratios=[1, 2])
fig.subplots_adjust(top=.8, left=.11, right=.95, bottom=.17, hspace=.14)
fig.text(.055,.92, f"Blackwood Creek  /  Outlet timing on {date}", weight="bold", fontsize=16)
fig.text(.055,.855, "Day of the largest 10-minute load difference between the two interval runs", color=muted, fontsize=11)
flow.stairs(day.mean_m3_s,edges,color=ink,linewidth=1.7,baseline=None)
flow.fill_between(edges, np.r_[day.mean_m3_s, day.mean_m3_s.iloc[-1]], step="post", color="#e1eef1")
flow.set_ylabel("Flow (m³/s)")
flow.set_ylim(bottom=0)
for m, name, color in zip(modes[1:], labels[1:], colors[1:]):
    kg = day[m+"_kg"]
    load.stairs(kg/1000, edges, color=color, label=f"{name}  ·  {kg.sum()/1000:,.2f} t", linewidth=1.8)
load.set_ylabel("Export (t per 10 min)")
load.set_xticks(np.arange(0,25,2))
load.set_xlim(0,24)
load.set_ylim(bottom=0)
load.legend(loc="upper left",frameon=False)
load.set_xlabel("Hour of model day",labelpad=8)
for panel in (flow, load):
    panel.grid(axis="x", color="#e1e6e9", lw=.7)
    panel.set_axisbelow(True)
fig.savefig(root / "pulse.png", dpi=150)
