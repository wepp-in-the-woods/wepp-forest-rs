"""Draw the report planning proofs from the two Linux replays and USGS comparison."""

import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

root = Path(__file__).resolve().parent
study = root.parents[2] / "work-packages/20261216_blackwood_cedar_110"
ink, grey, old, rust, light = "#15354b", "#536775", "#ba561e", "#00736e", "#cedadd"
plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 12,
        "text.color": ink,
        "axes.labelcolor": grey,
        "xtick.color": grey,
        "ytick.color": grey,
        "axes.titlecolor": ink,
        "axes.titleweight": "bold",
        "axes.linewidth": 0,
        "axes.titlelocation": "left",
        "axes.titlepad": 12,
        "axes.axisbelow": True,
        "xtick.major.size": 0,
        "ytick.major.size": 0,
        "grid.color": light,
        "grid.linewidth": 0.7,
        "axes.unicode_minus": False,
    }
)


def read(path):
    with path.open() as f:
        return list(csv.DictReader(f))


def save(fig, name):
    fig.savefig(root / (name + ".png"), dpi=205, bbox_inches="tight", pad_inches=0.12)
    plt.close(fig)


def bars(ax, labels, x, y, names, colors, lim, digits=2):
    ax.set_xlim(0, lim)
    ax.set_ylim(len(x) - 0.5, -0.7)
    ax.set_xticks([])
    ax.set_yticks(range(len(x)), labels, fontweight="bold", color=ink)
    ax.tick_params(axis="y", pad=13)
    for vals, offset, color in zip([x, y], [-0.17, 0.17], colors):
        for i, v in enumerate(vals):
            ax.barh(i + offset, v, height=0.27, color=color)
            ax.text(
                v + lim * 0.018,
                i + offset,
                f"{v:,.{digits}f}",
                color=color,
                va="center",
                weight="bold",
            )
    ax.legend(
        handles=[Patch(color=c, label=n) for n, c in zip(names, colors)],
        loc="lower left",
        bbox_to_anchor=(-0.02, 0.99),
        frameon=False,
        ncol=2,
        fontsize=12,
    )


examples = read(root / "examples.csv")
snow = sorted(
    (r for r in examples if r["case"].startswith("snow-")),
    key=lambda r: int(r["case"][5:]),
)
fig, ax = plt.subplots(figsize=(8, 3.05))
bars(
    ax,
    ["Light    50 kg/m³", "Medium    100 kg/m³", "Dense    200 kg/m³"],
    *[[float(row[c]) for row in snow] for c in ["beta6", "rust100"]],
    ["Forest WQbeta6", "Rust 1.0.0"],
    [old, rust],
    14.1,
)
ax.axvline(5.9, ls=(0, (3, 3)), color=ink, lw=1, zorder=0)
ax.text(
    5.9,
    -0.56,
    "5.90 mm fell",
    ha="center",
    fontsize=11,
    weight="bold",
    backgroundcolor="white",
)
ax.set_xlabel("Water stored in snow at the end of the day (mm)", labelpad=10)
save(fig, "snow")

fig, axes = plt.subplots(1, 2, figsize=(9.3, 3.6), gridspec_kw={"wspace": 0.21})
for ax, site, title, n, dt in zip(
    axes,
    ["black", "cedar"],
    ["Blackwood Creek", "Cedar Creek"],
    [16, 15],
    ["February 1986", "November 1999"],
):
    data = read(study / (site + "-plot.csv"))[12 : 12 + n]
    days = [int(r["month_or_date"][-2:]) for r in data]
    assert days == list(range(days[0], days[0] + len(days)))
    for col, color, ls, marker in [
        ("q", ink, "-", "o"),
        ("old-ref_q", rust, "--", "s"),
    ]:
        v = [float(row[col]) for row in data]
        ax.plot(days, v, color=color, lw=2.4, ls=ls, marker=marker, ms=4.6)
        ax.annotate(
            f"{max(v):.1f}",
            (days[v.index(max(v))], max(v)),
            xytext=(
                (28 if site == "cedar" else -25) if col == "old-ref_q" else 0,
                3 if col == "old-ref_q" else 8,
            ),
            textcoords="offset points",
            ha="center",
            weight="bold",
            color=color,
        )
    ax.set_ylim(0, 25 if site == "black" else 50)
    ax.set_xticks(days[::3])
    ax.set_title(title)
    ax.set_xlabel(dt, labelpad=7)
    ax.grid(axis="y")
axes[0].set_ylabel("Daily mean streamflow (m³/s)", labelpad=9)
fig.legend(
    [
        Line2D([], [], color=ink, marker="o"),
        Line2D([], [], color=rust, ls="--", marker="s"),
    ],
    ["USGS gauge", "Rust 1.0.0"],
    loc="lower center",
    bbox_to_anchor=(0.5, -0.24),
    ncol=2,
    frameon=False,
)
save(fig, "floods")

s = next(
    row
    for row in read(study / "sediment.csv")
    if row["case"] == "old-ref" and row["period"] == "test"
)
fig, ax = plt.subplots(figsize=(7.65, 3.15))
bars(
    ax,
    ["Two largest events", "Other 15 events", "Outside events"],
    *[
        [float(s[prefix + key + "_t"]) for key in ("top2", "other", "outside")]
        for prefix in ("obs_", "")
    ],
    ["Gauge estimate · suspended", "Rust 1.0.0 · total export"],
    [ink, rust],
    6200,
    0,
)
ax.set_xlabel(
    "Blackwood sediment during later scoring dates (metric tons)", labelpad=10
)
save(fig, "sediment")

fig, ax = plt.subplots(figsize=(8.6, 2.65))
furrow = [row for row in examples if row["case"] == "furrow"]
for key, color, y, name in [
    ("beta6", old, 1, "Forest WQbeta6"),
    ("rust100", rust, 0, "Rust 1.0.0"),
]:
    days = [int(row["julian_day"]) for row in furrow if float(row[key])]
    ax.hlines(y, 147, 211, color=light, lw=1)
    ax.scatter(days, [y] * len(days), color=color, s=80, zorder=3)
    for day in days:
        if day in (169, 170):
            ax.text(
                day,
                y + 0.20,
                "Day " + str(day),
                ha="center",
                color=color,
                weight="bold",
            )
ax.set_yticks([0, 1], ["Rust 1.0.0", "Forest WQbeta6"], color=ink, fontweight="bold")
ax.set_xticks([150, 160, 170, 180, 190, 200, 210])
ax.set_xlabel("Simulation day    /    Each dot marks one irrigation", labelpad=11)
ax.set_xlim(146, 212)
ax.set_ylim(-0.4, 1.55)
ax.axvspan(168, 171, color="#f5edda", zorder=-1)
save(fig, "irrigation")

ledger = read(root / "ledger.csv")
repaired = [r for r in ledger if r["classification"] in ("mixed", "repair")]
before = sum(r["ancestry"] == "Before or at beta" for r in repaired)
after = len(repaired) - before
assert (before, after) == (98, 136)
fig, ax = plt.subplots(figsize=(8.8, 1.7))
for start, number, c, label, detail in [
    (0, before, ink, "Through WQbeta6", "91 earlier  +  7 in December list"),
    (before, after, rust, "After WQbeta6", "135 in December list  +  1 later repair"),
]:
    ax.barh([0], [number], left=start, color=c, height=0.57, edgecolor="white", lw=2)
    ax.text(
        start + number / 2,
        0,
        str(number),
        color="white",
        weight="bold",
        ha="center",
        va="center",
        fontsize=18,
    )
    ax.text(
        start + number / 2,
        0.52,
        label,
        ha="center",
        va="center",
        weight="bold",
        fontsize=13,
        color=c,
    )
    ax.text(
        start + number / 2,
        -0.54,
        detail,
        ha="center",
        va="center",
        fontsize=10.7,
        color=c,
    )
ax.set(xlim=(0, 234), ylim=(-0.7, 0.7))
ax.axis("off")
save(fig, "history")

# Overview of the different kinds of checks used during development and evaluation.
fig, ax = plt.subplots(figsize=(9.2, 1.85))
ax.set(xlim=(0, 4), ylim=(0, 1))
ax.axis("off")
for i, (title, detail) in enumerate(
    [
        ("Match the inputs", "Same hillside,\nsame weather"),
        ("Trace differences", "Find the first day\nresults diverge"),
        ("Check the balance", "Follow the water\nand the soil"),
        ("Use observations", "Compare streamflow\nwith gauges"),
    ]
):
    x = i + 0.50
    ax.text(
        x,
        0.85,
        f"0{i + 1}",
        color="white",
        size=11,
        ha="center",
        va="center",
        weight="bold",
        bbox={"boxstyle": "circle,pad=.38", "fc": ink if i < 3 else rust, "ec": "none"},
    )
    if i < 3:
        ax.annotate(
            "",
            (x + 0.84, 0.85),
            (x + 0.16, 0.85),
            arrowprops={"arrowstyle": "->", "color": "#829ba7", "lw": 1.7},
        )
    ax.text(x, 0.57, title, weight="bold", ha="center", va="center", size=11.6)
    ax.text(
        x, 0.26, detail, ha="center", va="center", size=11, color=grey, linespacing=1.4
    )
save(fig, "method")
