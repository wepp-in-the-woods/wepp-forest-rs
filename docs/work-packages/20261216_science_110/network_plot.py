"""Compare daily means and sampled peaks at the outlet, with the same input passes."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from network import check


def main(old, new):
    data = [check(path) for path in (old, new)]
    assert data[0].keys() == data[1].keys()
    keys = sorted(k for k in data[0] if k[0] == 1909)
    dates = np.array([year + (day - 1) / 366 for _, year, day in keys])
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.4), sharex=True)
    fig.subplots_adjust(left=.094, right=.97, top=.81, bottom=.105, hspace=.35)
    ink = "#142e43"
    fig.text(.094, .931, "The outlet no longer releases a day of water in a single pulse",
             color=ink, size=19, weight="bold")
    fig.text(.094, .876, "560 reaches   /   1,349 unchanged daily passes   /   1990–2010   /   Outlet 1909",
             color="#456071", size=12)
    for rows, label, color in zip(data, ("Rollover before PR 4", "1.1.0 candidate"),
                                   ("#ad4d24", "#006e73")):
        peak = np.array([rows[k]["peak_runoff"] for k in keys])
        mean = np.array([rows[k]["runoff_volume"] for k in keys]) / 86400
        ratio = peak / mean
        print(label, "maximum peak, date, peak / mean, days consistent with one endpoint",
              max(peak), keys[peak.argmax()], max(ratio),
              np.isclose(ratio, 144, atol=0, rtol=np.finfo("f").eps).sum())
        for ax, v in zip(axes, (peak, ratio)):
            ax.plot(dates, v, lw=1.05, color=color, label=label)
    for ax, title in zip(axes, ("Daily peak discharge (m³/s)", "Daily peak divided by daily mean discharge")):
        ax.set_title(title, color=ink, loc="left", weight="bold", size=12)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#dce5eb")
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, colors=ink, pad=5)
        ax.set_xticks(range(1990, 2011, 2))
        ax.set_xlim(1990, 2011)
    axes[0].legend(frameon=False, loc="lower right", bbox_to_anchor=(1., 1.), ncol=2, fontsize=11)
    axes[1].set_yticks((0, 48, 96, 144))
    axes[1].set_ylim(-6, 154)
    fig.savefig(Path(__file__).with_name("network.png"), dpi=180)


if __name__ == "__main__":
    main(*sys.argv[1:])
