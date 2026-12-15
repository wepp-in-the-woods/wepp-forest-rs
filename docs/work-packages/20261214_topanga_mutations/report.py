"""Collect the six release-style plots and show agreement on signed changes."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from analyze import METRICS, select
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.lines import Line2D

INK = "#142F40"
SEA = "#006C76"
CLAY = "#BF491E"
MUTED = "#425F6C"
LIGHT = "#CAD9DD"
NAMES = ["Runoff depth", "Sediment delivery", "Peak flow"]
UNITS = ["mm", "kg/m", "mm/h"]
CAPTIONS = [
    "Control runoff ≥ 0.01 mm and positive mutated runoff. Both events must be present.",
    "Positive delivery in both runs at the original EBE precision of 0.1 kg/m. Steps along the axes reflect rounding.",
    "Control peak ≥ 0.36 mm/h and positive mutated peak. Gray points have no surface return flow in either run.",
]


def text(fig, x, y, value, size=11, color=INK, weight="normal", ha="left"):
    fig.text(x, y, value, fontsize=size, color=color, weight=weight, ha=ha, va="center")


def rule(fig, y):
    fig.add_artist(
        Line2D([0.04, 0.96], [y, y], lw=0.9, color=LIGHT, transform=fig.transFigure)
    )


def page(n, title, subtitle):
    fig = plt.figure(figsize=(16, 9.7), facecolor="white")
    text(
        fig,
        0.04,
        0.954,
        "TOPANGA    /    1980–2024     •     HILLSLOPE SENSITIVITY",
        10,
        SEA,
        "bold",
    )
    text(fig, 0.96, 0.954, f"{n:02d}    /    04", 10, MUTED, "bold", "right")
    text(fig, 0.04, 0.895, title, 24, INK, "bold")
    text(fig, 0.04, 0.842, subtitle, 13, MUTED)
    rule(fig, 0.8)
    rule(fig, 0.069)
    text(
        fig,
        0.04,
        0.036,
        "Rust  c1cb58f     /     Forest  23918d27f     •     140 hillslopes per scenario     •     280 controls and 1,088 mutations per model",
        10,
        MUTED,
    )
    return fig


def overview(work, ledger, pdf):
    responses = pd.read_csv(work / "responses.csv")
    assert (
        (responses[["forest_only", "rust_only", "different_2x", "different_5x"]] == 0)
        .all()
        .all()
    )
    flips = responses.opposite.sum()
    fig = page(
        1,
        "How closely do Rust and Forest agree on the effect of a mutation?",
        f"Both models selected the same pairs and flagged the same twofold and fivefold changes. Opposite signs occurred in {flips} responses.",
    )
    for i, (key, (label, _, _)) in enumerate(METRICS.items()):
        left, right = [select(ledger, m, key) for m in ["forest", "rust"]]
        assert left.index.equals(right.index)
        x = left.y - left.x
        y = right.y - right.x
        loc = 0.04 + 0.316 * i
        center = loc + 0.144
        text(fig, center, 0.751, f"{NAMES[i]}  ({UNITS[i]})", 14, INK, "bold", "center")
        ax = fig.add_axes([loc + 0.029, 0.318, 0.230, 0.38])
        # A smooth signed scale keeps values close to zero visible. Tick
        # values are physical units. These widths affect display only.
        width = [0.01, 0.1, 0.01][i]
        ticks = [
            [-1, -0.1, 0, 0.1, 1],
            [-10, -1, -0.1, 0, 0.1, 1, 10],
            [-10, -1, -0.1, 0, 0.1, 1, 10],
        ][i]
        bound = 1.25 * max(x.abs().max(), y.abs().max())
        ax.set_xscale("asinh", linear_width=width)
        ax.set_yscale("asinh", linear_width=width)
        ax.set(xlim=(-bound, bound), ylim=(-bound, bound))
        ax.set_aspect("equal")
        for setter in [ax.set_xticks, ax.set_yticks]:
            setter(ticks, labels=[f"{v:g}".replace("-", "−") for v in ticks])
        ax.minorticks_off()
        ax.set_axisbelow(True)
        ax.grid(color="#E0EAEC", lw=0.6)
        ax.tick_params(colors=MUTED, labelsize=9, length=0, pad=5)
        for spine in ax.spines.values():
            spine.set_color(LIGHT)
        ax.axhline(0, lw=0.8, color=LIGHT)
        ax.axvline(0, lw=0.8, color=LIGHT)
        ax.plot([-bound, bound], [-bound, bound], lw=1.2, ls="--", color="#728F95")
        ax.scatter(x, y, s=7, color=SEA, alpha=0.7, linewidths=0, rasterized=True)
        opposite = (x * y) < 0
        ax.scatter(
            x[opposite],
            y[opposite],
            s=42,
            color=CLAY,
            edgecolors="white",
            linewidths=0.7,
            zorder=5,
        )
        if opposite.any():
            j = (y - x)[opposite].abs().idxmax()
            ax.annotate(
                f"P{left.hill[j]}",
                (x[j], y[j]),
                xytext=(12, -14 if i == 0 else 12),
                textcoords="offset points",
                fontsize=10,
                color=CLAY,
                weight="bold",
            )
        ax.set_xlabel("Forest change", color=INK, labelpad=6)
        ax.set_ylabel("Rust change", color=INK, labelpad=5)
        text(
            fig,
            center,
            0.24,
            f"{len(x):,} pairs    •    {opposite.sum()} opposite signs",
            11,
            INK,
            "bold",
            "center",
        )
        text(
            fig,
            center,
            0.202,
            f"Maximum gap   {(y - x).abs().max():.4g} {UNITS[i]}",
            11,
            MUTED,
            "normal",
            "center",
        )
    text(
        fig,
        0.04,
        0.143,
        "Each point shows mutated minus control for one date and hillslope. Dashed lines mark equality. Orange identifies opposite signs.",
        11,
    )
    text(
        fig,
        0.04,
        0.106,
        "Both axes use an inverse hyperbolic sine scale to show small changes near zero. The next three pages reproduce the original study plots.",
        10,
        MUTED,
    )
    fig.savefig(work / "parity.png", dpi=160)
    pdf.savefig(fig, dpi=180)
    plt.close(fig)


def report(work):
    stats = pd.read_csv(work / "counts.csv").set_index(["model", "metric"])
    ledger = pd.read_parquet(work / "pairs.parquet")
    plt.rcParams.update({"pdf.fonttype": 42, "font.family": "DejaVu Sans"})
    with PdfPages(work / "topanga-mutations.pdf") as pdf:
        overview(work, ledger, pdf)
        for i, (_, (label, _, _)) in enumerate(METRICS.items()):
            fig = page(i + 2, f"Figure {i + 1}    /    {NAMES[i]}", CAPTIONS[i])
            for model, loc in [("rust", 0.025), ("forest", 0.509)]:
                text(
                    fig,
                    loc + 0.233,
                    0.755,
                    model.capitalize(),
                    16,
                    SEA if model == "rust" else INK,
                    "bold",
                    "center",
                )
                ax = fig.add_axes([loc, 0.22, 0.466, 0.514])
                ax.imshow(
                    plt.imread(work / model / "figures" / f"mutation-{i + 1}.png")
                )
                ax.axis("off")
                row = stats.loc[(model, label)]
                text(
                    fig,
                    loc + 0.233,
                    0.178,
                    f"{row.n:,} eligible    •    {row.outside_2x:,} beyond 2×    •    {row.outside_5x:,} beyond 5×    •    {row.outside_axis_limits:,} outside axes",
                    11,
                    INK,
                    "bold",
                    "center",
                )
            text(
                fig,
                0.04,
                0.107,
                "Both axes use the same model. Counts include off-scale points. A ratio below ½ or above 2 crosses the twofold guides. The fivefold guides use ⅕ and 5.",
                10,
                MUTED,
            )
            pdf.savefig(fig, dpi=240)
            plt.close(fig)


if __name__ == "__main__":
    report(Path(sys.argv[1]))
