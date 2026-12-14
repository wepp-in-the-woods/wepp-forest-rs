"""Show each model's response on the same axes for each hourly case."""

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import StrMethodFormatter
from sweep import RATIOS

work = Path(sys.argv[1])
with (work / "totals.csv").open() as f:
    data = {
        (int(r["id"]), r["model"], r["ratio"]): r
        for r in csv.DictReader(f)
        if r["mode"] == "hourly"
    }

ink = "#183347"
plt.rcParams.update(
    {
        "font.size": 10,
        "text.color": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "axes.labelcolor": ink,
    }
)
fig, axes = plt.subplots(2, 3, figsize=(12, 6.6))
fig.subplots_adjust(
    left=0.094, right=0.97, bottom=0.14, top=0.78, wspace=0.31, hspace=0.38
)
fig.text(
    0.035, 0.932, "How anisotropy changes hillside exports", size=20, weight="bold"
)
fig.text(
    0.036,
    0.873,
    "Hourly water balance   /   Annual averages over the full record   /   Rust markers overlap current Forest",
    size=11,
)
grid = RATIOS[1:]
for i, (site, name) in enumerate([(1600, "McMinnville road"), (748, "Dayton burn")]):
    for j, (key, label) in enumerate(
        [
            ("lateral_mm_yr", "Lateral flow (mm/yr)"),
            ("Q_mm_yr", "Surface runoff (mm/yr)"),
            ("yield_t_ha_yr", "Sediment (t/ha/yr)"),
        ]
    ):
        ax = axes[i, j]
        if not i:
            ax.set_title(label, fontsize=12, weight="bold", pad=11)
        if not j:
            ax.set_ylabel(name, fontsize=12, weight="bold", labelpad=9)
        for model, legend, style in [
            (
                "old",
                "WEPP 260430",
                {"color": "#ae4e04", "marker": "^", "ms": 5, "ls": "--"},
            ),
            ("forest", "Current Forest", {"color": "#006c7c", "lw": 2.5}),
            (
                "rs",
                "Rust",
                {
                    "color": "#172b45",
                    "marker": "o",
                    "markerfacecolor": "white",
                    "markeredgewidth": 1.65,
                    "ms": 6,
                    "ls": "none",
                },
            ),
        ]:
            ax.plot(
                list(map(float, grid)),
                [float(data[site, model, r][key]) for r in grid],
                label=legend,
                **style,
            )
        ax.set_xscale("log")
        ax.set_xticks(list(map(float, grid)), grid)
        ax.minorticks_off()
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=5)
        if i and j == 2:
            ax.set_yticks([25, 27, 29, 31, 33, 35])
        ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#d9e1e6")
        ax.margins(y=0.12, x=0.06)
        if not i:
            ax.set_ylim(bottom=0)
fig.legend(
    *axes[0, 0].get_legend_handles_labels(),
    loc="upper right",
    bbox_to_anchor=(0.975, 0.99),
    ncol=3,
    frameon=False,
    handlelength=2.5,
    columnspacing=1.35,
)
fig.text(
    0.52,
    0.038,
    "Horizontal / vertical saturated conductivity ratio (log scale)",
    ha="center",
    size=11,
)
fig.savefig(work / "response.png", dpi=155)
