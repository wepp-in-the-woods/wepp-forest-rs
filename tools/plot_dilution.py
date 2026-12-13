"""Plot Qiu observations against two selected trajectories from replay_dilution.py."""
import csv
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def main(folder):
    with (folder/"samples.csv").open() as f:
        rows = [r for r in csv.DictReader(f) if r["native"] == "off" and r["dose"] == "5000"]
    fig, axes = plt.subplots(1, 3, figsize=(11, 4.2))
    fig.subplots_adjust(top=.67, bottom=.19, left=.067, right=.975, wspace=.25)
    fig.text(.067,.91,"High wheat straw   /   5,000 mg C per kg of soil", size=16, weight="bold")
    for ax, field, title, unit in zip(axes, ("no3", "atom", "nitrate_label"),
            ("Nitrate N", "Nitrate enrichment", "Fertilizer N in nitrate"),
            ("mg N/kg", "atom % ¹⁵N", "mg N/kg")):
        for mode, key, name, color, style in [
            ("base", "observed_"+field, "Observed (approx.)", "#162b36", "o-"),
            ("base", field, "Base", "#006f73", "-"),
            ("nh4_75", field, "75% to ammonium", "#b34810", "--")]:
            points = [(int(r["day"]), float(r[key])) for r in rows if r["mode"] == mode]
            assert len(points) == 8
            ax.plot(*zip(*points), style, color=color, label=name, markersize=4, lw=2)
        ax.set_title(title+"  ("+unit+")", loc="left", weight="bold", size=10)
        ax.set(xlim=(0,57), ylim=(0,None), xticks=[1,7,14,28,42,56], xlabel="Incubation day")
        ax.tick_params(length=0,pad=6, labelsize=9)
        ax.grid(axis="y",color="#dae2e5",lw=.7)
        ax.spines[:].set_visible(False)
    fig.legend(*axes[0].get_legend_handles_labels(),loc="lower left",bbox_to_anchor=(.056,.762),ncol=3,frameon=False)
    fig.savefig(folder/"wheat.png", dpi=145)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
