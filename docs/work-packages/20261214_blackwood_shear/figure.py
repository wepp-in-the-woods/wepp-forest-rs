"""Compare downstream shear rules with uniform controls on fixed validation dates."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
s = pd.read_csv(root / "scores.csv").query("period=='test'").set_index("trial")
names = [
    "uniform",
    "area_quarter",
    "order_quarter",
    "area_half",
    "order_half",
    "area_full",
    "order_full",
    "area_anchored",
    "control_area",
    "order_anchored",
    "control_order",
]
s = s.loc[names]
ink, area, order, grey = "#17344b", "#05776b", "#bd5927", "#6a7f92"
colors = [
    area
    if n.startswith("area")
    else order
    if n.startswith("order")
    else ink
    if n == "uniform"
    else grey
    for n in names
]
labels = []
for n, row in s.iterrows():
    if row.min_pa == row.max_pa:
        labels.append(f"Uniform   {row.mean_pa:.2f} Pa")
    else:
        label = "Area" if n.startswith("area") else "Order"
        labels.append(f"{label}   {row.min_pa:.1f} → {row.max_pa:.1f} Pa")
plt.rcParams.update(
    {"font.size": 10, "text.color": ink, "xtick.color": ink, "ytick.color": ink}
)
fig, axes = plt.subplots(
    1, 3, figsize=(12, 6.7), gridspec_kw={"width_ratios": [1.2, 1, 0.72]}
)
fig.subplots_adjust(left=0.215, right=0.98, top=0.76, bottom=0.14, wspace=0.21)
fig.text(
    0.035,
    0.917,
    "Blackwood Creek  /  Higher critical shear downstream",
    size=18,
    weight="bold",
)
fig.text(
    0.035,
    0.855,
    "January 1986 to September 1992     •     Fixed erodibility and corrected channel widths     •     USGS 10336660",
    size=11,
)
y = np.arange(len(s), dtype=float)
y[7:] += 0.45
y[9:] += 0.25
for index, (ax, column, label, note) in enumerate(
    zip(
        axes,
        ["quiet_kg", "largest_two_kg", "hits"],
        ["Between storms¹", "Two 1986 floods", "Within ±50%"],
        [
            f"{s.obs_quiet_kg.iloc[0] / 1000:,.0f} t observed",
            f"{s.obs_largest_two_kg.iloc[0] / 1000:,.0f} t observed",
            "17 events",
        ],
        strict=True,
    )
):
    values = s[column] if index == 2 else s[column] / 1000
    upper = 17 if index == 2 else values.max() * 1.26
    ax.set_xlim(0, upper)
    ax.set_ylim(y[-1] + 0.55, -0.6)
    ax.set_yticks(y, labels if index == 0 else [""] * len(s))
    ax.set_xticks([])
    ax.set_title(label, loc="left", size=12, pad=26, weight="bold")
    ax.text(0, 1.018, note, transform=ax.transAxes, color="#51687b")
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, pad=10)
    bars = ax.barh(y, values, height=0.59, color=colors)
    text = [f"{v:,.0f} t" if index != 2 else str(int(v)) for v in values]
    ax.bar_label(bars, labels=text, padding=5)
    for k in [6, 8]:
        ax.axhline((y[k] + y[k + 1]) / 2, color="#cbd6dc", lw=0.8)
fig.text(
    0.035,
    0.069,
    "¹ 1,729 days outside observed events without hillslope surface runoff. The top seven trials average 19 Pa by reach length.",
)
fig.text(
    0.035,
    0.03,
    "The last two pairs share a mean shear within each pair. USGS measures suspended load. WEPP reports total export.",
)
fig.savefig(root / "shear.png", dpi=130)
