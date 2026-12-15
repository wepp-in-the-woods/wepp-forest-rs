"""Show each held-out event relative to its measured suspended load."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

root = Path(sys.argv[1])
d = pd.read_csv(root / "events.csv", parse_dates=["start"])
ink, base, fit, shade = "#193348", "#a54c27", "#145e93", "#d4ebd9"
fig, axes = plt.subplots(1, 2, figsize=(12, 7.35))
fig.subplots_adjust(left=0.124, right=0.957, top=0.779, bottom=0.18, wspace=0.43)
fig.text(
    0.035,
    0.921,
    "How often did sediment predictions land within ±50%?",
    color=ink,
    weight="bold",
    size=19,
)
fig.text(
    0.036,
    0.865,
    "Held-out events ordered by observed load, largest first. Dates mark the start of each event.",
    color=ink,
    size=11,
)
for ax, (site, title) in zip(
    axes,
    [(10336660, "Blackwood Creek"), (14139800, "South Fork Bull Run")],
    strict=True,
):
    s = d[(d.site == site) & (d.period == "test")]
    g = s.pivot(index="start", columns="trial", values="error_pct")
    g = g.reindex(
        s[s.trial == "baseline"].sort_values("observed_kg", ascending=False).start
    )
    n = len(g)
    ix = np.arange(n)
    ax.axvspan(-50, 50, color=shade)
    ax.axvline(0, lw=1, color="#759e85")
    ax.grid(axis="x", color="#dde4e8", lw=0.7)
    ax.set_axisbelow(True)
    ax.hlines(ix, g.baseline, g.calibrated, color="#7f939f", lw=1)
    for key, color, marker in [("baseline", base, "o"), ("calibrated", fit, "D")]:
        ax.scatter(
            g[key],
            ix,
            color=color,
            marker=marker,
            edgecolor="white",
            lw=0.6,
            s=40,
            zorder=4,
        )
    ax.spines[:].set_visible(False)
    ax.set_xscale("symlog", linthresh=100)
    ticks = [-100, -50, 0, 50, 100, 200, 500, 1000, 2000, 5000]
    right = max(205, g[["baseline", "calibrated"]].max().max() * 1.25)
    ticks = [t for t in ticks if t < right]
    ax.set(
        yticks=ix,
        yticklabels=g.index.strftime("%d %b %Y"),
        xticks=ticks,
        xticklabels=[str(t) for t in ticks],
        xlim=(-115, right),
        ylim=(n - 0.45, -0.55),
        xlabel="Error relative to observed load (%)",
    )
    ax.tick_params(length=0, colors=ink, pad=6, labelsize=9)
    a, b = [g[k].between(-50, 50).sum() for k in ("baseline", "calibrated")]
    ax.set_title(
        f"{title}     {a}/{n} → {b}/{n}",
        loc="left",
        fontsize=12,
        weight="bold",
        color=ink,
        pad=13,
    )
fig.legend(
    handles=[
        Line2D([], [], marker="o", color=base, ls="", label="Original"),
        Line2D([], [], marker="D", color=fit, ls="", label="Calibrated"),
        Patch(facecolor=shade, label="Within ±50%"),
    ],
    ncol=3,
    frameon=False,
    loc="lower left",
    bbox_to_anchor=(0.025, 0.06),
)
fig.text(
    0.034,
    0.032,
    "Negative values indicate underprediction. The scale is logarithmic above +100%. USGS measures suspended load. WEPP predicts total export.",
    color=ink,
    fontsize=9.7,
)
fig.savefig(root / "events.png", dpi=148)
