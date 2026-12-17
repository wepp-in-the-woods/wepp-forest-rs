"""Draw the original McKenzie timing experiment. Run here with Matplotlib."""
import csv
from pathlib import Path

import matplotlib.pyplot as plt

with Path("../../work-packages/20261217_five_minute/p4.csv").open() as f:
    rows = [r for r in csv.DictReader(f) if int(r["start_min"]) < 120]
minutes = [int(r["start_min"]) for r in rows]
assert minutes == list(range(0, 120, 5))
rates = [float(r["peak_mm_h"] or 0) for r in rows]
hourly = [sum(rates[i : i + 12]) / 12 for i in (0, 12)]
export = [float(r["kg_m"] or 0) for r in rows]

plt.rcParams.update({"font.size": 11, "text.color": "#193849", "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False})
fig, (flow, soil) = plt.subplots(2, figsize=(8.1, 4.0), sharex=True, layout="constrained")
for ax in (flow, soil):
    ax.grid(axis="y", color="#dde6e9")
    ax.set_axisbelow(True)
    ax.set_xticks(range(0,121,15))
    ax.set_xlim(0,120)
    ax.tick_params(length=0, pad=6)
flow.bar(minutes, rates, width=4.8, align="edge", color="#126682",label="Five-minute mean")
flow.stairs(hourly,[0,60,120],baseline=None,color="#282433",lw=2,ls="--",label="Hourly mean")
flow.set_ylabel("Direct runoff\n(mm/h)")
flow.legend(loc="upper right",frameon=False)
flow.set_yticks([0,50,100])
soil.bar(minutes, export, width=4.8, align="edge", color="#ab5529")
soil.set_ylabel("Export per five\nminutes (kg/m)")
soil.set_xlabel("Minutes after midnight")
soil.annotate("8.26 kg/m in one interval",xy=(17.5,8),xytext=(45,7),
              arrowprops={"arrowstyle":"->","color":"#803c1b","connectionstyle":"arc3,rad=.07"})
fig.savefig("storm.pdf", metadata={"CreationDate":None,"ModDate":None})
