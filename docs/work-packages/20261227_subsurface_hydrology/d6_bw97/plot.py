"""Draw from the committed tables, independent of local run archives."""

import sys
from pathlib import Path

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
INK = "#18283e"
SLATE = "#48596d"
OLD = "#ac5a00"
NEW = "#007b74"


def draw(target):
    mpl.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.spines.left": False,
            "axes.edgecolor": "#c1cbd4",
            "text.color": INK,
            "xtick.color": SLATE,
            "ytick.color": SLATE,
            "axes.labelcolor": SLATE,
        }
    )
    x = pd.read_csv(HERE / "hourly.csv").query('trial=="nov" and date=="1997-01-01"')
    z = pd.read_csv(HERE / "contacts.csv").query('trial=="nov"')
    fig, axes = plt.subplots(3, 2, figsize=(11, 8.75))
    fig.subplots_adjust(
        top=0.774, left=0.085, right=0.965, wspace=0.23, hspace=0.65, bottom=0.083
    )
    fig.text(
        0.046,
        0.956,
        "Blackwood Creek   /   January 1, 1997",
        fontsize=20,
        weight="bold",
    )
    fig.text(
        0.046,
        0.913,
        "Distributed hillslopes   •   Original surface geometry   •   Hourly exchange   •   Common precipitation and snow model",
        color=SLATE,
    )
    fig.legend(
        handles=[
            Line2D([0], [0], color=OLD, ls="--", lw=2.2, label="Inherited drainage"),
            Line2D([0], [0], color=NEW, lw=2.2, label="D6 competing drainage"),
        ],
        loc="upper center",
        bbox_to_anchor=(0.5, 0.908),
        ncol=2,
        frameon=False,
    )
    for j, hill in enumerate([101, 561]):
        hourly = x[x.hill == hill]
        for i, ax in enumerate(axes[:, j]):
            ax.set_axisbelow(True)
            ax.tick_params(length=0, pad=5)
            ax.grid(axis="y" if i < 2 else "x", color="#e0e6ec", lw=0.8)
            if i < 2:
                ax.set(
                    xlim=(0, 24),
                    xticks=np.arange(0, 25, 3),
                    ylim=(0, 30 if i == 0 else 25),
                    xlabel="Hour ending",
                    ylabel="mm/h",
                )
                ax.axvspan(6 if j == 0 else 1, 8 if j == 0 else 10, facecolor="#e9eff6")
            else:
                ax.set(xlim=(0, 105), xlabel="Lateral water removed (mm)")
                ax.invert_yaxis()
        axes[0, j].text(
            0,
            1.28,
            f"Hill {hill}   /   {970 if j == 0 else 380} mm profile",
            transform=axes[0, j].transAxes,
            fontsize=14,
            fontweight="bold",
            color=INK,
        )
        for i, label in enumerate(
            [
                "Water accepted by the soil",
                "Surface runoff at the toe",
                "Lateral withdrawal by layer depth (mm)",
            ]
        ):
            axes[i, j].set_title(label, loc="left", fontsize=11, pad=8, color=SLATE)
        for arm, color, style, dy in [
            ("candidate", NEW, "-", 0.2),
            ("legacy", OLD, "--", -0.2),
        ]:
            rows = hourly[hourly.arm == arm]
            for ax, key in zip(axes[:2, j], ["intake", "direct"], strict=True):
                ax.stairs(
                    rows[key].to_numpy(),
                    np.arange(25),
                    baseline=None,
                    color=color,
                    ls=style,
                    lw=2.2,
                )
            bands = z[(z.hill == hill) & (z.arm == arm)]
            y = np.arange(len(bands))
            ax = axes[2, j]
            ax.barh(
                y + dy,
                bands.lateral,
                height=0.36,
                color=color,
                hatch="///" if arm == "legacy" else "",
                edgecolor="white",
                lw=0.2,
            )
            ax.set_yticks(
                y,
                [f"{a}–{b}" for a, b in zip(bands.top, bands.bottom, strict=True)],
                fontsize=9,
            )
            for k, value in enumerate(bands.lateral):
                if value > 0:
                    ax.text(
                        value + 1.3,
                        k + dy,
                        f"{value:.1f}",
                        fontsize=8,
                        va="center",
                        color=color,
                    )
    fig.text(
        0.046,
        0.016,
        "Shading marks the hours when intake diverged most. Both surface peaks occurred in hour 10. Values are simulated.",
        fontsize=9,
        color=SLATE,
    )
    fig.savefig(target, dpi=144)


if __name__ == "__main__":
    draw(Path(sys.argv[1]))
