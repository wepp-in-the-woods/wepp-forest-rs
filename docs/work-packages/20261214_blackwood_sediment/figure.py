"""Compare event accuracy with the timing of mass export for the primary fit."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
events = pd.read_csv(root / "events.csv", parse_dates=["start"]).query(
    "flow=='rock25' and period=='test'"
)
part = pd.read_csv(root / "partition.csv").query("flow=='rock25'")
ink, blue, orange = "#142e45", "#34759d", "#bb4924"
plt.rcParams.update(
    {
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "font.size": 10,
    }
)
fig, (ax, bars) = plt.subplots(
    1, 2, figsize=(12, 6.8), gridspec_kw={"width_ratios": [1, 1.05]}
)
fig.subplots_adjust(left=0.135, bottom=0.16, right=0.965, top=0.78, wspace=0.45)
fig.text(
    0.04,
    0.92,
    "Blackwood Creek  /  Sediment export after streamflow calibration",
    size=18,
    weight="bold",
)
fig.text(
    0.04,
    0.865,
    "USGS 10336660    •    January 1986 to September 1992    •    Kcb 0.65, bedrock conductivity ×0.25, snow threshold 0 °C",
    size=11,
)
a, b = [events[events.pa == p].sort_values("event") for p in (19, 10)]
y = np.arange(len(a))
ax.set_xscale("log")
ax.axvspan(0.5, 1.5, color="#dbefe5")
ax.axvline(1, lw=1, color="#59836d", ls="--")
ax.hlines(y, a.ratio, b.ratio, lw=1.5, color="#8799a4")
for e, c, m in [(a, blue, "s"), (b, orange, "o")]:
    ax.scatter(e.ratio, y, color=c, marker=m, s=38, edgecolor="white", lw=0.7, zorder=3)
ax.set_yticks(y, a.start.dt.strftime("%d %b %Y"))
ax.set_ylim(len(y) - 0.4, -0.6)
ax.set_xlim(0.04, 2.55)
ax.set_xticks(
    [0.05, 0.1, 0.2, 0.5, 1, 1.5, 2], ["0.05", "0.1", "0.2", "0.5", "1", "1.5", "2"]
)
ax.minorticks_off()
ax.set_xlabel("Modeled / observed event mass", labelpad=10)
ax.set_title("Events by start date", loc="left", weight="bold", pad=14)
for label in ax.get_yticklabels()[2:4]:
    label.set_fontweight("bold")


def tonnes(pa, col):
    s = part[part.pa == pa].set_index("group")[col] / 1000
    return [
        s["largest_two"],
        s["other_events"],
        s[s.index.str.startswith("outside")].sum(),
    ]


for offset, values, color, label in [
    (-0.21, tonnes(19, "obs_kg"), ink, "USGS"),
    (0, tonnes(19, "export_kg"), blue, "19 Pa"),
    (0.21, tonnes(10, "export_kg"), orange, "10 Pa"),
]:
    rects = bars.barh(
        np.arange(3) + offset, values, height=0.18, color=color, label=label
    )
    bars.bar_label(rects, labels=[f"{x:,.0f}" for x in values], padding=5, fontsize=10)
bars.set_yticks(
    range(3), ["Feb & Mar\n1986 floods", "Other 15\nevents", "Outside\nevents"]
)
bars.set_ylim(2.5, -0.5)
bars.set_xlim(0, 10300)
bars.set_xticks(
    [0, 2500, 5000, 7500, 10000], ["0", "2,500", "5,000", "7,500", "10,000"]
)
bars.set_title("Total mass by period", loc="left", weight="bold", pad=14)
bars.set_xlabel("Sediment (metric tonnes)", labelpad=10)
bars.legend(loc="upper right", frameon=False)
for panel in (ax, bars):
    panel.spines[:].set_visible(False)
    panel.tick_params(length=0, pad=7)
    panel.grid(axis="x", color="#dae2e9", lw=0.65)
    panel.set_axisbelow(True)
fig.text(
    0.04,
    0.035,
    "Green marks the ±50% range. USGS measures suspended sediment. WEPP reports total outlet export.",
    color="#425969",
)
fig.savefig(root / "events.png", dpi=145)
