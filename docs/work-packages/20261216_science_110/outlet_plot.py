"""Display integrated outlet volumes for the first isolated artificial crest."""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

here = Path(__file__).parent
rows = np.genfromtxt(here / "outlet.csv", delimiter=",", names=True)
time = np.r_[0, rows["end_s"] / 3600]
ink, gray, old, new = "#142e43", "#435e71", "#ad4d24", "#006e73"
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.8))
fig.subplots_adjust(left=.075, right=.97, top=.70, bottom=.17, wspace=.25)
fig.text(.034, .886, "A short pulse or a full day of flow?", size=21, weight="bold", color=ink)
fig.text(.034, .798, "Outlet 1909   /   February 19, 1990   /   Same 1,349 daily input passes",
         size=12, color=gray)
for ax, col, name, color in ((a, "parent_m3", "Before the routing repair", old),
                            (b, "candidate_m3", "1.1.0 candidate", new)):
    v = rows[col]
    cumulative = np.r_[0, np.cumsum(v)] / 1000
    ax.plot(time, cumulative, lw=2.8, color=color)
    ax.fill_between(time, cumulative, color=color, alpha=.075)
    ax.text(.985, .96 if ax == a else .72, f"{v.sum():,.0f} m³", ha="right",
            transform=ax.transAxes, size=13, weight="bold", color=color)
    ax.set_title(name, loc="left", color=ink, weight="bold", pad=12)
    ax.set_axisbelow(True)
    ax.grid(axis="y", color="#dae5eb")
    ax.spines[:].set_visible(False)
    ax.set_xlim(0, 24)
    ax.set_ylim(0, 620)
    ax.set_xticks([0, 6, 12, 18, 24])
    ax.tick_params(length=0, pad=6, colors=gray)
    ax.set_xlabel("Hours from midnight", color=gray, labelpad=7)
a.set_ylabel("Cumulative volume (thousand m³)", color=gray, labelpad=9)
a.text(2, 330, "All the water left\nin the first 20 minutes.", size=12, color=old)
b.text(1, 450, "All 144 intervals\ncarried water.", size=12, color=new)
fig.savefig(here / "outlet.png", dpi=180)
