"""Plot mass-matched trials and the held-out sandy-loam example."""

import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd

root = Path(sys.argv[1])
b = pd.read_csv(root / "baseline.csv")
g = pd.read_csv(root / "grid.csv").merge(b)
h = pd.read_csv(root / "hill42.csv").query("date >= '2050-01-01' and april_kg_m > 0")
ink = "#183448"
blue = "#137877"
orange = "#c2542c"
purple = "#73509a"
plt.rcParams.update(
    {
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#cfd8dc",
        "font.size": 10,
    }
)
fig = plt.figure(figsize=(11.4, 8.3))
gs = fig.add_gridspec(
    2, 2, left=0.09, right=0.97, top=0.865, bottom=0.13, wspace=0.29, hspace=0.65
)
fig.text(
    0.035,
    0.95,
    "Matching the sediment total can hide missed storms",
    fontsize=19,
    weight="bold",
)
fig.text(
    0.035,
    0.91,
    "Disturbed hillslopes   /   100 years of McKenzie weather   /   April 2026 Forest as a reference simulation",
    fontsize=11,
)
a = fig.add_subplot(gs[0, 0])
fit = g[(g.april_fit > 0) & (g.april_test > 0) & (abs(g.fit / g.april_fit - 1) <= 0.1)]
ok = fit[abs(fit.test / fit.april_test - 1) <= 0.1]
a.hist(
    ok.april_hits / ok.april_positive,
    bins=np.linspace(0, 1, 11),
    color=blue,
    rwidth=0.92,
)
a.xaxis.set_major_formatter(mt.PercentFormatter(1))
a.set(
    xlim=(0, 1),
    xlabel="Days within ±50% of positive reference loads",
    ylabel="Slope and parameter combinations",
)
a.set_title(
    f"{len(ok)} trials match both 50-year totals within 10%",
    fontsize=11,
    weight="bold",
    loc="left",
    pad=10,
)
t = fig.add_subplot(gs[0, 1])
colors = [ink, blue, orange, purple]
labels = ["April Forest", "Current Rust", "Half critical shear", "April peak in Rust"]
fields = ["april_kg_m", "rust_kg_m", "half_shear_kg_m", "swapped_kg_m"]
all_days = pd.read_csv(root / "hill42.csv").query("date >= '2050-01-01'")
bars = t.bar(np.arange(4), all_days[fields].sum(), color=colors, width=0.7)
t.bar_label(bars, fmt="%.1f", padding=3)
t.set_xticks(
    np.arange(4),
    ["April\nForest", "Current\nRust", "Half critical\nshear", "April peak\nin Rust"],
)
t.set(ylabel="Sediment delivered (kg/m)", ylim=(0, 68))
t.set_title(
    "Low-severity sandy-loam forest, 2050–2099",
    fontsize=11,
    weight="bold",
    loc="left",
    pad=10,
)
ax = fig.add_subplot(gs[1, :])
xs = np.arange(len(h))
for j, (name, c, col) in enumerate(zip(labels, colors, fields, strict=True)):
    ax.bar(xs + (j - 1.5) * 0.2, h[col], width=0.19, color=c, label=name)
ax.set_xticks(xs, [s.replace("-", "\n", 1) for s in h.date])
ax.set_xlim(-0.6, len(h) - 0.4)
ax.set_ylabel("Daily sediment (kg/m)")
ax.set_title(
    "The same slope on all 11 days with sediment in the reference run in the second half",
    weight="bold",
    fontsize=12,
    loc="left",
    pad=33,
)
ax.legend(loc="lower left", ncol=4, frameon=False, bbox_to_anchor=(-0.01, 1))
for panel in (a, t, ax):
    panel.set_axisbelow(True)
    panel.tick_params(length=0, pad=5)
    panel.grid(axis="y", color="#dae3e7", linewidth=0.65)
fig.text(
    0.09,
    0.032,
    "Halving critical shear also generates sediment on five additional days. The April peak substitution is a diagnostic using the reference peaks.",
    fontsize=9,
)
fig.savefig(root / "equifinality.png", dpi=155)
