"""Actual event intervals and peak magnitudes, with no assumption about peak time."""

import ast
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.ticker as mt
import numpy as np
import pandas as pd

work = Path(sys.argv[1])
report = work / "report"
p = pd.read_pickle(work / "paired.pkl")
ink = "#162f46"
orange = "#c44e25"
teal = "#00796d"
blue = "#3c6ba3"
gray = "#566d80"
plt.rcParams.update(
    {
        "text.color": ink,
        "axes.labelcolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.spines.left": False,
        "axes.edgecolor": "#bdccd5",
        "font.size": 10,
    }
)
fig, axs = plt.subplots(3, 1, figsize=(11.2, 9.3))
fig.subplots_adjust(left=0.095, right=0.69, top=0.839, bottom=0.105, hspace=0.68)
fig.text(
    0.045,
    0.947,
    "Storm intensity and hillslope peak runoff",
    fontsize=20,
    weight="bold",
)
fig.text(
    0.045,
    0.909,
    "Rainfall varies through the storm. Horizontal lines mark the two peak rates, whose times are unknown.",
    color=gray,
    fontsize=11,
)
records = []
events = [
    (42, "2065-04-12", "Mixed runoff"),
    (93, "2088-02-10", "Soil return only"),
    (44, "2079-07-16", "Storm runoff only"),
]
for ax, (i, day, title) in zip(axs, events, strict=True):
    r = p.loc[(p.id == i) & (p.date == day)].iloc[0]
    t = pd.Timestamp(day)
    key = f"shape,{t.year},{t.dayofyear},"
    with (work / f"hourly/{i}.csv").open() as f:
        matches = [s[len(key) :] for s in f if s.startswith(key)]
    assert len(matches) == 1
    profile = np.array(ast.literal_eval(matches[0]))
    edges = np.r_[0, profile[:, 0] / 3600]
    rain = profile[:, 1] * 3.6e6
    np.testing.assert_allclose(np.diff(edges) @ rain, r.prcp, rtol=1e-6)
    assert np.all(np.diff(edges) > 0)
    for lo, hi, rate in zip(edges[:-1], edges[1:], rain, strict=True):
        records.append(
            {
                "id": i,
                "date": day,
                "start_h": lo,
                "end_h": hi,
                "rain_mm_h": rate,
                "climate_peak_mm_h": r.peak_input,
                "april_mm_h": r.april,
                "forest_mm_h": r.forest,
                "rust_mm_h": r.rust,
            }
        )
    ax.set(
        yscale="log",
        xlim=(0, edges[-1]),
        ylim=(0.9, 800),
        yticks=[1, 3, 10, 30, 100, 300],
    )
    ax.set_axisbelow(True)
    ax.yaxis.set_major_formatter(mt.FormatStrFormatter("%g"))
    ax.tick_params(which="both", length=0, pad=5)
    ax.grid(axis="y", color="#e1e8ed", lw=0.7)
    ax.stairs(rain, edges, baseline=0.9, fill=True, color="#dce9f6")
    ax.stairs(rain, edges, color=blue, baseline=None, lw=2)
    ax.axhline(r.rust, color=teal, lw=2.3)
    ax.axhline(r.april, color=orange, ls=(0, (5, 3)), lw=2)
    ax.set_ylabel("Rate (mm/h)")
    ax.set_xlabel("Hours since storm start", labelpad=3)
    ax.set_title(
        f"{title}   ·   Hill {i}   ·   {t:%d %b %Y}",
        loc="left",
        weight="bold",
        fontsize=12,
        pad=9,
    )
    for y, label, val, c in [
        (0.9, "Peak rate (mm/h)", None, ink),
        (0.68, "Rain interval", rain.max(), blue),
        (0.47, "wepp_260430", r.april, orange),
        (0.26, "Current Rust", r.rust, teal),
    ]:
        ax.text(
            1.06, y, label, color=c, weight="bold", transform=ax.transAxes, va="center"
        )
        if val is not None:
            ax.text(
                1.45,
                y,
                f"{val:.2f}",
                ha="right",
                color=c,
                weight="bold",
                transform=ax.transAxes,
                va="center",
            )
    ax.text(
        1.06,
        0.02,
        f"{r.prcp:g} mm over {r.hours:.2f} h",
        color=gray,
        transform=ax.transAxes,
    )
fig.text(
    0.047,
    0.025,
    "Logarithmic vertical scale. Blue steps show model rainfall intervals. The bottom two peak lines nearly coincide. Groups use current runoff sources.",
    fontsize=9,
    color=gray,
)
fig.savefig(report / "storm_curves.png", dpi=170)
pd.DataFrame(records).to_csv(
    report / "storm_curves.csv", index=False, float_format="%.12g"
)
fig, axes = plt.subplots(1, 3, figsize=(12, 5.3), sharey=True)
fig.subplots_adjust(top=0.718, bottom=0.215, left=0.07, right=0.975, wspace=0.16)
fig.text(
    0.05,
    0.927,
    "How peaks compare with the rain that drove them",
    weight="bold",
    fontsize=19,
)
fig.text(
    0.05,
    0.857,
    "Positive paired runoff peaks on rain days without melt. Each curve ranks its own rates within the same slope-days.",
    size=11,
    color=gray,
)
rain = p[(p.peak_input > 0) & (p["melt"] == 0)]
for ax, (group, title) in zip(
    axes,
    [
        ("storm", "Storm runoff only"),
        ("return", "Soil return only"),
        ("mixed", "Mixed runoff"),
    ],
    strict=True,
):
    z = rain[rain.group == group]
    assert len(z) > 0
    prob = np.geomspace(0.001, 0.5, 300)
    for k, label, c, style in [
        ("peak_input", "Climate peak intensity", blue, "-"),
        ("april", "wepp_260430", orange, "--"),
        ("rust", "Current Rust", teal, "-"),
    ]:
        ax.plot(prob * 100, z[k].quantile(1 - prob), lw=2.3, label=label, c=c, ls=style)
    ax.set(
        xscale="log",
        yscale="log",
        xlim=(50, 0.1),
        ylim=(0.4, 600),
        xticks=[50, 10, 1, 0.1],
        yticks=[0.5, 1, 3, 10, 30, 100, 300],
        xlabel="Exceedance (%)",
    )
    ax.set_title(
        f"{title}   ·   {len(z):,}", fontsize=11, weight="bold", loc="left", pad=10
    )
    ax.tick_params(which="both", length=0, pad=4)
    ax.xaxis.set_major_formatter(mt.FormatStrFormatter("%g"))
    ax.yaxis.set_major_formatter(mt.FormatStrFormatter("%g"))
    ax.grid(color="#e0e6eb")
axes[0].set_ylabel("Peak rate (mm/h)")
axes[0].legend(loc="upper left", frameon=False, fontsize=9)
fig.text(
    0.05,
    0.059,
    "Blue shows the input climate peak before interval averaging. A lower exceedance percentage indicates a rarer, larger peak.",
    size=10,
    color=gray,
)
fig.savefig(report / "intensity_distribution.png", dpi=165)
