"""Show timing and loads on the original unmatched spring window."""

import sys
from pathlib import Path

import matplotlib
import pandas as pd

matplotlib.use("Agg")
import matplotlib.dates as mdates
from matplotlib import pyplot as plt

work = Path(sys.argv[1])
report = work / "report"
d = pd.read_csv(
    report / "unmatched_days.csv", index_col="date", parse_dates=["date"]
).loc["1991-05-27":"1991-06-17"]
dates = pd.date_range("1980-01-01", "1992-12-31")
for case in ["T1e-1", "exclude_lateral", "no_erosion"]:
    d[case] = (
        pd.read_csv(work / case / "routed/water_events.csv")
        .set_axis(dates)
        .outlet_sediment_kg
    )
d.to_csv(report / "spring.csv", float_format="%.12g")
fig, (q, s) = plt.subplots(2, 1, figsize=(10, 7.1), sharex=True)
fig.subplots_adjust(left=0.093, right=0.97, top=0.815, bottom=0.132, hspace=0.52)
ink = "#19334b"
teal = "#007c79"
orange = "#c45521"
fig.text(
    0.093,
    0.932,
    "Blackwood Creek    /    27 May – 17 June 1991",
    size=18,
    weight="bold",
    color=ink,
)
fig.text(
    0.093,
    0.884,
    "All transport trials retain the same combined discharge at the outlet.",
    size=11,
    color=ink,
)
q.plot(d.index, d.obs_m3 / 86400, "o-", ms=4, lw=2, color=ink, label="USGS")
q.plot(d.index, d.outlet_m3 / 86400, "o-", ms=4, lw=2, color=orange, label="Modeled")
q.set_title(
    "Daily mean discharge (m³/s)", loc="left", color=ink, size=12, weight="bold"
)
q.legend(loc="upper left", ncol=2, frameon=False)
s.set_title("Daily sediment (tonnes)", loc="left", color=ink, size=12, weight="bold")
for col, label, color, style in [
    ("obs_kg", "USGS suspended load", ink, "o-"),
    ("sim_kg", "Reference", orange, "o-"),
    ("T1e-1", "Bed transmissivity 0.1 m²/s", "#855697", "--"),
    ("exclude_lateral", "Lateral share excluded", teal, "-"),
    ("no_erosion", "No channel detachment", "#81939e", ":"),
]:
    s.plot(d.index, d[col] / 1000, style, lw=2, ms=3.5, color=color, label=label)
s.legend(loc="upper left", ncol=1, frameon=False, fontsize=9)
for ax in [q, s]:
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", color="#d9e2e9")
    ax.set_axisbelow(True)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, colors=ink, pad=5)
    ax.set_xlim(d.index[0], d.index[-1])
s.set_xticks(d.index[::3])
s.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
fig.text(
    0.093,
    0.035,
    "The model reports total sediment. Source exclusions only affect the sediment calculation.",
    color=ink,
    size=9,
)
fig.savefig(report / "spring.png", dpi=170)
