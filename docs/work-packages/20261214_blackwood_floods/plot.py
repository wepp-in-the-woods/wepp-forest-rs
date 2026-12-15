"""Fixed-window outlet hydrographs, loads and liquid inputs."""

import sys
from pathlib import Path

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

folder = Path(sys.argv[1])
data = pd.read_csv(folder / "daily.csv", parse_dates=["date"])
ink = "#183448"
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
fig, axes = plt.subplots(3, 2, figsize=(10, 7.1), sharex="col", sharey="row")
fig.subplots_adjust(
    left=0.105, right=0.97, top=0.805, bottom=0.115, hspace=0.17, wspace=0.085
)
fig.text(
    0.04, 0.95, "Blackwood Creek  |  February and March 1986", size=17, weight="bold"
)
fig.text(
    0.04,
    0.91,
    "More winter precipitation reaches the soil at −1 °C. Both runs miss the largest sediment loads.",
    size=11,
)
for col, (start, end) in enumerate(
    [("1986-02-13", "1986-02-22"), ("1986-03-06", "1986-03-11")]
):
    a, b, c = axes[:, col]
    for ax in [a, b, c]:
        ax.axvspan(
            pd.Timestamp(start) - pd.Timedelta(hours=12),
            pd.Timestamp(end) + pd.Timedelta(hours=12),
            color="#ecf1f4",
        )
        ax.grid(axis="y", color="#d7dfe5", lw=0.6)
        ax.set_axisbelow(True)
        ax.tick_params(length=0, pad=4)
        ax.set_ylim(bottom=0, auto=True)
    c.set_xlim(
        pd.Timestamp(start) - pd.Timedelta(days=3),
        pd.Timestamp(end) + pd.Timedelta(days=3),
    )
    c.xaxis.set_major_locator(mdates.DayLocator(interval=3))
    c.xaxis.set_major_formatter(mdates.DateFormatter("%b %d"))
    for name, color, label in [
        ("rock25", "#137877", "Calibrated KGE fit, 0 °C"),
        ("k65M1", "#bf4b22", "Alternative NSE fit, −1 °C"),
    ]:
        x = (
            data[data.model == name]
            .set_index("date")
            .loc[
                pd.Timestamp(start) - pd.Timedelta(days=3) : pd.Timestamp(end)
                + pd.Timedelta(days=3)
            ]
        )
        if name == "rock25":
            a.bar(x.index, x.precipitation_mm, color="#adbbc5", label="Precipitation")
            b.plot(x.q, "o-", ms=3, c=ink, label="USGS 10336660")
            c.plot(x.sed / 1000, "o-", ms=3, c=ink)
        a.plot(x.liquid_input_mm, "o-", ms=3, color=color, label=label)
        b.plot(x.sim_q, "o-", ms=3, color=color)
        c.plot(x.outlet_sediment_kg / 1000, "o-", ms=3, color=color)
    for ax in [a, b, c]:
        ax.set_ylim(bottom=0)
for ax, label in zip(
    axes[:, 0], ["Water (mm/day)", "Mean flow (m³/s)", "Sediment (t/day)"], strict=True
):
    ax.set_ylabel(label)
fig.legend(
    *(
        [
            list(axes[0, 0].get_legend_handles_labels()[i])
            + list(axes[1, 0].get_legend_handles_labels()[i])
            for i in [0, 1]
        ]
    ),
    loc="upper center",
    bbox_to_anchor=(0.51, 0.885),
    ncol=4,
    frameon=False,
    fontsize=9,
)
fig.text(
    0.07,
    0.033,
    "Shading marks the scoring windows. Top lines show liquid input. Sediment compares WEPP total delivery with USGS suspended load.",
    size=9,
)
fig.savefig(folder / "floods.png", dpi=150)
