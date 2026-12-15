"""Compare the frozen flow fit and sediment tradeoffs with the same gauge windows."""

import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
from matplotlib import pyplot as plt
from matplotlib.ticker import StrMethodFormatter

here = Path(__file__).resolve().parent
work = Path(sys.argv[1])
p = int((work / "selected").read_text())
pick = (work / "best").read_text()
f = pd.read_csv(here / "flow.csv")
s = pd.read_csv(here / "scores.csv")
e = pd.read_csv(here / "events.csv", parse_dates=["start"])
e = e[e.period.eq("test")]
fig, axes = plt.subplots(
    2, 2, figsize=(13, 8.5), gridspec_kw={"height_ratios": [1, 1.15]}
)
fig.subplots_adjust(
    left=0.075, bottom=0.12, right=0.966, top=0.836, wspace=0.23, hspace=0.48
)
ink = "#173145"
teal = "#007c72"
rust = "#b74e15"
blue = "#3969ad"
fig.text(
    0.075,
    0.94,
    "Blackwood Creek   /   Water first, then sediment",
    fontsize=21,
    fontweight="bold",
    color=ink,
)
fig.text(
    0.075,
    0.897,
    "USGS 10336660     •     Fit on 1982–85     •     Evaluate on 1986–September 1992     •     Daily discharge and event loads",
    color="#4c6576",
    fontsize=11,
)
for ax in axes.ravel():
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, labelsize=9, colors=ink, pad=5)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#e3e9ee")


def title(ax, text):
    ax.set_title(text, fontsize=12, loc="left", pad=13, fontweight="bold", color=ink)


ax = axes[0, 0]
title(ax, "Daily flow sensitivity to precipitation")
for period, metric, label, c, style in [
    ("train", "kge", "Fit KGE", blue, "-"),
    ("test", "kge", "Later KGE", teal, "-"),
    ("test", "nse", "Later NSE", rust, "--"),
]:
    a = f[f.period.eq(period)]
    ax.plot(
        a.precip_pct - 100, a[metric], style, marker="o", color=c, label=label, ms=4
    )
ax.axvline(p - 100, color=ink, lw=0.9, ls=":")
ax.set_xlabel("Added precipitation (%)")
ax.set_ylabel("Efficiency")
ax.legend(frameon=False, ncol=3, fontsize=9, loc="lower left")

ax = axes[0, 1]
title(ax, "Settling and remobilization interact")
data = s[
    (s.period == "fit")
    & (s.precip_pct == p)
    & (s.K_factor == 1)
    & (s.shear_Pa == 19)
    & s.share.notna()
]
for share, c in [(1, teal), (0.5, blue), (0.1, rust)]:
    a = data[data.share == share].sort_values("settling")
    ax.semilogx(
        a.settling, a.outside_t, marker="o", color=c, ms=4, label=f"{share:.0%} share"
    )
ax.set_xticks([1e-4, 1e-3, 1e-2, 0.1, 1], ["0.0001", "0.001", "0.01", "0.1", "1"])
ax.yaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
ax.set_ylabel("Outside events, fit years (t)")
ax.set_xlabel("Settling factor at K = 10⁻⁶ and 19 Pa")
ax.legend(frameon=False, fontsize=9, loc="lower left")

ax = axes[1, 0]
title(ax, "Event accuracy and excess transport")
for period, c in [("fit", blue), ("test", teal)]:
    a = s[(s.period == period) & (s.precip_pct == p) & s.settling.notna()]
    ax.scatter(
        a.outside_t,
        a.hits,
        color=c,
        alpha=0.58,
        s=33,
        label="Fit" if period == "fit" else "Later",
    )
    z = a[a.case == pick]
    ax.scatter(
        z.outside_t, z.hits, facecolor=c, edgecolor=ink, s=170, marker="*", zorder=5
    )
ax.plot([], [], marker="*", ls="none", color=ink, label="Selected", ms=11)
ax.set_xscale("log")
ax.set_xlabel("Outside observed events (t, log scale)")
ax.set_ylabel("Events within ±50%")
ax.set_ylim(-0.6, s.hits.max() + 2.6)
ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper left")

ax = axes[1, 1]
title(ax, "Later events in chronological order")
ax.axhspan(0.5, 1.5, color="#dfefe9")
x = np.arange(17)
for case, c, label, dx in [
    (f"daily{p}", ink, "Daily", -0.20),
    (f"q{p}_d1_r1_k1_t19", rust, "Unit factors", 0),
    (pick, teal, "Selected", 0.20),
]:
    a = e[e.case == case].sort_values("start")
    ax.scatter(x + dx, a.ratio, color=c, s=23, label=label)
ax.set_xticks(x[::2], a.start.dt.strftime("%b\n%Y").values[::2])
ax.set_yscale("log")
ax.set_yticks(
    [0.01, 0.05, 0.1, 0.5, 1, 1.5, 5, 10], [0.01, 0.05, 0.1, 0.5, 1, 1.5, 5, 10]
)
lo, hi = ax.get_ylim()
ax.set_ylim(lo, hi * 4)
ax.set_ylabel("Simulated / measured (log scale)")
ax.legend(frameon=False, fontsize=9, ncol=3, loc="upper left")
fig.text(
    0.075,
    0.025,
    "Green band marks ±50%. All three event series use the selected precipitation. The gauge measures suspended sediment and the model reports total export.",
    fontsize=9,
    color="#4c6576",
)
fig.savefig(here / "calibration.png", dpi=170)

# Synchronized hydrographs and sediment series expose the timing of false alarms.
sys.path.insert(0, str(here.parents[1] / "20261215_channel_armoring"))
from data import gauge

g = gauge("black")
f = pd.read_csv(work / "flows.csv", index_col="date", parse_dates=["date"])
g["chosen"] = pd.read_csv(
    work / pick / "out/water_events.csv"
).outlet_sediment_kg.values
g["daily"] = pd.read_csv(
    work / f"p{p}" / "routed/water_events.csv"
).outlet_sediment_kg.values
g["unit"] = pd.read_csv(
    work / f"q{p}_d1_r1_k1_t19" / "out/water_events.csv"
).outlet_sediment_kg.values
fig, axes = plt.subplots(2, 3, figsize=(13.8, 7.2), sharex="col")
fig.subplots_adjust(
    top=0.80, left=0.067, right=0.98, bottom=0.145, hspace=0.31, wspace=0.24
)
fig.text(
    0.067,
    0.93,
    "Blackwood Creek   /   Storm timing and spring export",
    fontsize=20,
    weight="bold",
    color=ink,
)
fig.text(
    0.067,
    0.876,
    "Daily discharge above and sediment export below. Shading marks the fixed observed event windows. Vertical scales vary by window.",
    fontsize=10,
    color=ink,
)
ranges = [
    ("1982-10-18", "1982-11-03", "October 1982   ·   fit"),
    ("1986-02-08", "1986-03-18", "February–March 1986   ·   later"),
    ("1991-02-25", "1991-06-25", "Spring 1991   ·   later"),
]
for i, (start, end, tag) in enumerate(ranges):
    a, b = axes[:, i]
    x = g.loc[start:end]
    q = f.loc[start:end]
    for ax in a, b:
        ax.spines[:].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#e3e9ee")
        ax.tick_params(length=0, labelsize=9, colors=ink, pad=4)
        for _, event in x[x.event > 0].groupby("event"):
            ax.axvspan(
                event.index[0] - pd.Timedelta(hours=12),
                event.index[-1] + pd.Timedelta(hours=12),
                color="#e3efed",
                zorder=-2,
            )
    title(a, tag)
    a.plot(q.index, q.obs, color=ink, label="Gauge", lw=1.9)
    a.plot(q.index, q["100"], color=rust, ls="--", label="Unscaled", lw=1.5)
    a.plot(q.index, q[str(p)], color=teal, label=f"+{p - 100}%", lw=1.7)
    b.plot(x.index, x.obs_sed / 1000, color=ink, label="Gauge", lw=1.9)
    b.plot(x.index, x.daily / 1000, color=blue, ls="--", label="Daily", lw=1.5)
    b.plot(x.index, x.unit / 1000, color=rust, ls=":", label="Unit", lw=1.7)
    b.plot(x.index, x.chosen / 1000, color=teal, label="Selected", lw=1.6)
    b.set_yscale("log")
    b.set_ylim(bottom=min(x.obs_sed[x.obs_sed > 0].min() / 1000, 0.1) / 2)
    b.set_xticks(
        x.index[np.linspace(0, len(x) - 1, 4, dtype=int)],
        x.index[np.linspace(0, len(x) - 1, 4, dtype=int)].strftime("%b %d"),
    )
    a.set_ylim(bottom=0.0)
    b.set_xlim(x.index.min(), x.index.max())
axes[0, 0].set_ylabel("Daily mean (m³/s)")
axes[1, 0].set_ylabel("Tonnes per day (log scale)")
for i, ax in enumerate(axes[:, 0]):
    fig.legend(
        *ax.get_legend_handles_labels(),
        frameon=False,
        fontsize=9,
        ncol=4,
        loc="lower center",
        bbox_to_anchor=(0.26 if i == 0 else 0.74, 0.025),
        title="Discharge" if i == 0 else "Sediment under selected precipitation",
        title_fontsize=9,
    )
fig.savefig(here / "hydrographs.png", dpi=160)
