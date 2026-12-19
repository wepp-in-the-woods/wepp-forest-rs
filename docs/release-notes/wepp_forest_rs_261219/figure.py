"""Original drawings for draft 0.1. Run with Python and matplotlib from this directory."""
import csv
import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np

mpl.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.spines.left": False, "axes.edgecolor": "#8899A0",
                     "pdf.fonttype": 42, "axes.titlelocation": "left",
                     "axes.titleweight": "bold", "axes.titlesize": 11})
blue, rust = "#11536B", "#A74117"


def panel(labels, height=2.6):
    fig, axes = plt.subplots(1, len(labels), figsize=(7.05, height), layout="constrained")
    for ax, title in zip(np.atleast_1d(axes), labels):
        ax.set_title(title, pad=9, color=blue)
        ax.grid(axis="y", color="#DBE4E7", lw=.65)
        ax.tick_params(axis="y", length=0)
        ax.set_axisbelow(True)
    return fig, axes


def save(fig, name):
    fig.savefig(name + ".pdf", metadata={"CreationDate": None, "ModDate": None})


with open("storm.csv", encoding="utf-8") as data:
    rows = list(csv.DictReader(data))
fig, axes = panel(["Hillslope delivery", "Watershed outlet"])
for ax, name in zip(axes, ["hill", "outlet"]):
    for version, color, style in [("120", rust, "--"), ("121", blue, "-")]:
        ax.stairs([float(x[name + version]) for x in rows],
                  [0] + [int(x["end_s"]) / 60 for x in rows], baseline=None, color=color,
                  ls=style, lw=2, label="1.2." + version[-1])
    ax.set(ylim=(0, 2.55), xlim=(0, 120), xticks=range(0, 121, 20), xlabel="Minutes after midnight")
    ax.legend(frameon=False)
axes[0].set_ylabel("10-minute mean (m³/s)")
save(fig, "storm")

fig, ax = panel(["Potential response above critical shear"], 2.24)
x = np.linspace(0, 5, 201)
e = np.maximum(x - 1, 0)
ax.plot(x, e * np.sqrt(e), lw=2, color=blue, label="Loose deposits")
ax.plot(x, e, lw=2, ls="--", color=rust, label="Fresh substrate")
ax.set(xlabel="Applied shear / critical shear", ylabel="Stress term / C", yticks=range(0, 9, 2),
       xlim=(0, 5.02), ylim=(-.25, 8.25))
ax.legend(frameon=False, loc="upper left")
save(fig, "stress")

fig, axes = panel(["Hydraulic slope", "Seven-year sediment export"], 2.45)
ax, bar = axes
ax.plot([0, 1, 1.5], [1, 1, 1.5], lw=3, color=blue, label="1.2.1")
ax.plot([0, 1, 1.5], [0, 1, 1.5], lw=1.7, ls="--", color=rust, label="Previous rule")
ax.scatter([0], [0], facecolor="white", edgecolor=rust, clip_on=False, zorder=4)
ax.scatter([0], [1], color=blue, clip_on=False, zorder=4)
ax.set(xlabel="Input mean (cm per 100 m)", ylabel="Applied (cm per 100 m)",
       xticks=[0, .5, 1, 1.5], xlim=(0, 1.5), ylim=(0, 1.65))
ax.legend(loc="lower right", frameon=False, fontsize=9)
values = [311.187, 605.435]
bars = bar.bar(["Previous rule", "Minimum"], values, width=.55, color=[rust, blue])
bar.bar_label(bars, fmt="%.1f", padding=3)
bar.set(ylabel="Dry metric tons at outlet", ylim=(0, 725))
save(fig, "slope")

# Numerical reach test, 20261218_short_storm_peaks/package.md, independent reach check.
fig, ax = panel(["A two-minute inflow pulse routed through 894 m of channel"], 2.25)
step = [5, 10, 15, 30, 60, 120, 600]
q = [.938565, .937201, .928954, .924435, .851818, .525927, .123274]
ax.axhline(.939609, ls="--", color=rust, label="Analytical crest")
ax.semilogx(step, q, "o-", lw=1.7, color=blue, label="Computed crest")
ax.set(xlabel="Routing interval (s, logarithmic scale)", ylabel="Discharge (m³/s)",
       ylim=(0, 1.06), xticks=step, xticklabels=step)
ax.minorticks_off()
ax.legend(frameon=False, loc="lower left")
save(fig, "resolution")

with open("annual.csv", encoding="utf-8") as data:
    yearly = list(csv.DictReader(data))
fig, ax = panel(["Blackwood Creek sediment leaving the watershed"], 2.42)
years = np.array([int(x["year"]) for x in yearly])
for code, offset, color in [("120", -.19, rust), ("121", .19, blue)]:
    ax.bar(years + offset, [float(x["out_kg_" + code]) / 1000 for x in yearly],
           width=.36, color=color, label="1.2." + code[-1], hatch="//" if code == "120" else "",
           edgecolor="white", linewidth=.4)
ax.set(ylabel="Dry metric tons", xticks=years, xlabel="Calendar year", ylim=(0, 186))
ax.legend(frameon=False, loc="upper right")
save(fig, "blackwood")
