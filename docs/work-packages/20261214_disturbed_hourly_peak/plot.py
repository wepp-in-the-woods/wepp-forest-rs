"""Same-event comparison of the legacy estimates and the maximum hourly mean."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
f = root / "peak-study"
p = pd.read_pickle(root / "peak-days.pkl")
legacy = p[p.april > p.peak_input]
ink = "#172e46"
orange = "#c54e23"
teal = "#007971"
purple = "#69489c"
gray = "#586d82"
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
    }
)
fig, (ax, b) = plt.subplots(1, 2, figsize=(11.7, 5.55))
fig.subplots_adjust(top=0.735, bottom=0.22, left=0.081, right=0.955, wspace=0.32)
fig.text(
    0.04,
    0.925,
    "Where legacy runoff peaks exceed peak rainfall",
    fontsize=19,
    weight="bold",
)
fig.text(
    0.04,
    0.86,
    "The same 2,007 simulated slope-days across the Disturbed matrix. The rainfall comparison uses climate peak intensity.",
    size=10.5,
    color=gray,
)
for name, color, label in [
    ("april", orange, "wepp_260430"),
    ("rust", teal, "Current Rust"),
    ("open_peak", purple, "openWEPP hourly mean"),
]:
    r = np.sort(legacy[name] / legacy.peak_input)
    ax.plot(r, np.arange(1, len(r) + 1) / len(r) * 100, c=color, lw=2.4, label=label)
ax.axvline(1, color=gray, ls="--", lw=1)
ax.set(
    xscale="log",
    xlim=(0.001, 25),
    ylim=(0, 101),
    xticks=[0.001, 0.01, 0.1, 1, 10],
    xlabel="Peak runoff / peak rain intensity",
    ylabel="Cumulative share (%)",
)
ax.xaxis.set_major_formatter(mt.FormatStrFormatter("%g"))
ax.set_title(
    "A   Peak rates relative to rain", loc="left", size=12, weight="bold", pad=13
)
ax.legend(loc="upper left", frameon=False, fontsize=9)
b.scatter(legacy.packed_rate, legacy.april, s=9, color=orange, alpha=0.42, linewidths=0)
b.plot([0, 600], [0, 600], ls="--", c=gray, lw=1)
b.set(
    xlim=(0, max(600, legacy.packed_rate.max() * 1.02)),
    ylim=(0, 600),
    xlabel="Soil return / active excess duration (mm/h)",
    ylabel="Legacy runoff peak (mm/h)",
)
b.set_title(
    "B   Legacy redistribution of soil return",
    loc="left",
    size=12,
    weight="bold",
    pad=13,
)
for i, dt, xy in [(42, "2065-04-12", (206, 122)), (93, "2088-02-10", (245, 518))]:
    r = legacy[(legacy.id == i) & (legacy.date == dt)].iloc[0]
    b.annotate(
        f"Hill {i}  ·  {r.april:.1f} mm/h",
        (r.packed_rate, r.april),
        xytext=xy,
        arrowprops={"arrowstyle": "->", "color": ink},
        fontsize=9,
    )
for panel in (ax, b):
    panel.tick_params(which="both", length=0, pad=5)
    panel.set_axisbelow(True)
    panel.grid(color="#dae3e7", lw=0.65)
fig.text(
    0.04,
    0.062,
    "A ratio of 1 means equal rates. openWEPP reports the largest hourly mean. The other models report event peak estimates.",
    size=9,
    color=gray,
)
fig.savefig(f / "rates.png", dpi=165)

hours = pd.read_csv(f / "hours.csv")
fig, panels = plt.subplots(3, 1, figsize=(10, 7.6), sharex=True, sharey=True)
fig.subplots_adjust(top=0.82, bottom=0.13, left=0.10, right=0.96, hspace=0.54)
fig.text(
    0.05, 0.94, "What contributes to the openWEPP hourly peak?", size=18, weight="bold"
)
fig.text(
    0.05,
    0.895,
    "Bars show the depths passed to WB16. The largest combined bar gives the peak hourly mean in mm/h.",
    size=10,
    color=gray,
)
for panel, i in zip(panels, [42, 93, 20], strict=True):
    d = hours[hours.id == i]
    panel.bar(d.hour, d.excess_mm, color=teal, label="Direct excess")
    panel.bar(
        d.hour,
        d.saturation_mm,
        bottom=d.excess_mm,
        color=purple,
        label="Saturation return",
    )
    panel.set_title(
        f"Hill {i}   ·   {d.date.iloc[0]}     /     {d.total_mm.sum():.2f} mm daily runoff",
        loc="left",
        size=11,
        weight="bold",
    )
    panel.set(ylim=(0, 23), xlim=(0.35, 24.65), yticks=[0, 10, 20], xticks=range(1, 25))
    panel.tick_params(length=0, pad=4, labelbottom=True)
    panel.grid(axis="y", color="#dae3e7", lw=0.65)
    panel.set_axisbelow(True)
    high = d.loc[d.total_mm.idxmax()]
    panel.text(
        high.hour + 0.6,
        high.total_mm + 0.45,
        f"{high.total_mm:.2f}",
        size=10,
        weight="bold",
    )
panels[0].legend(loc="upper right", frameon=False, fontsize=9)
panels[1].set_ylabel("Runoff depth per bin (mm)")
panels[-1].set_xlabel("Model hour")
fig.text(
    0.05,
    0.025,
    "The climate gives no measured storm start time. Hill 20 has 21.28 mm of liquid input on a 2.80 mm precipitation day.",
    size=9,
    color=gray,
)
fig.savefig(f / "hourly.png", dpi=155)
