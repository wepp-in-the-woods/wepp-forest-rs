"""D5 fixed-input contrasts and independent transport check."""

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

w = Path(sys.argv[1])
m = pd.read_csv(w / "matched.csv").query('mode==3 and start=="1996-12-16" and steps==8')
part = (
    pd.read_csv(w / "partition.csv")
    .query("window=='pre'")
    .pivot(index="variant", columns="n", values="lateral")
)
probes = pd.read_csv(w / "transport.csv").query("case=='pulse' and limited==1")
fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
a, b, c, d = axes.flat
colors = ["#b86209", "#007775"]
for method, group in m.groupby("limited"):
    for ax, when, key in [(a, "pre", "lateral"), (b, "storm", "returned")]:
        frame = group[group.window == when].sort_values("n")
        ax.plot(
            np.arange(len(frame)),
            frame[key],
            ["o--", "s-"][method],
            color=colors[method],
            label=["Cascade", "Integrated"][method],
        )
        ax.set_xticks(range(len(frame)), [f"{80 / n:g}" for n in frame.n])
        ax.set_xlabel("Soil spacing (m)")
        ax.set_ylabel("Plane depth (mm)")
        ax.legend(loc="lower right", frameon=False)
a.set_title("Dec 16–31, 1996  ·  terminal lateral export")
b.set_title("Jan 1, 1997  ·  soil return under fixed intake")
labels = [
    "Cascade",
    "Activating donor only",
    "0–200 mm only",
    "200–400 mm only",
    "Below 400 mm only",
    "All layers",
]
key = [7, 1, 6, 4, 5, 0]
delta = (part[160] - part[80]).loc[key]
bars = c.barh(labels, delta, color=[colors[0]] + ["#647381"] * 4 + [colors[1]])
c.axvline(0, color="#2d3440", lw=0.7)
c.invert_yaxis()
c.bar_label(bars, fmt="%+.3f", padding=3, fontsize=9)
c.set_xlim(-0.12, 0.56)
c.set_xlabel("0.5 m minus 1 m (mm)")
c.set_title("December  ·  lateral export change")
for step, style, color in [(8, "s-", colors[1]), (120, "o--", "#485692")]:
    f = probes.query("steps==@step").sort_values("dx", ascending=False)
    d.plot(-np.log2(f.dx), f["mean"] - 80.5, style, color=color, label=f"{step}/h")
d.axhspan(-0.1, 0.1, color="#dfeee4", label="±0.1 h")
d.axhline(0, color="#31333b", lw=0.6)
d.set_xticks(range(-2, 4), ["4", "2", "1", "0.5", "0.25", "0.125"])
d.set_xlabel("Soil spacing (m)")
d.set_ylabel("Centroid minus 80.5 h (h)")
d.set_title("Independent pulse  ·  integrated timing error")
d.legend(loc="lower right", frameon=False)
for ax in axes.flat:
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="x" if ax == c else "y", alpha=0.2)
    ax.set_axisbelow(True)
fig.suptitle(
    "Blackwood prescribed inputs at 8 intervals/h   |   Separate pulse at 1 m/h",
    fontsize=15,
    color="#1a2a42",
)
fig.savefig(w / "comparison.png", dpi=155)
