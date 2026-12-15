"""Plot the observed 24-hour profile and the independent intervention."""

import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from probe import DATES

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "20261214_topanga_mutations")
)
from analyze import save, select
from incongruence import classify


def check_peaks(work):
    ledger = pd.read_parquet(work / "joined.parquet")
    records = []
    for model, prefix in [("rust", ""), ("forest", "f_")]:
        peaks = select(ledger, model, "peak")
        pairs = ledger.loc[
            peaks.index[(classify(peaks) > 0) & (peaks.scenario == "undisturbed")]
        ]
        for side in ["base", "mut"]:
            t = pairs.filter(
                regex="^" + prefix + "(storm|early|last|es|residue)_" + side + "$"
            )
            keep = (
                (t[prefix + "storm_" + side] == 0)
                & (t[prefix + "last_" + side] > t[prefix + "early_" + side])
                & (t[prefix + "residue_" + side] > t[prefix + "es_" + side])
            )
            pairs = pairs.loc[keep]
        sign = np.where(pairs.direction == "plus", 1, -1)
        row = {"model": model, "pairs": len(pairs)}
        for key in ["residue", "early", "last"]:
            response = (
                pairs[prefix + key + "_mut"] - pairs[prefix + key + "_base"]
            ) * sign
            for label, mask in [
                ("same", response > 0),
                ("tie", response == 0),
                ("inverse", response < 0),
            ]:
                row[key + "_" + label] = mask.sum()
        measured = (pairs[model + "_peak_mut"] - pairs[model + "_peak_base"]) * 3.6e6
        hourly = (pairs[prefix + "last_mut"] - pairs[prefix + "last_base"]) * 1000
        row["max_abs_peak_change_error_mm_h"] = (measured - hourly).abs().max()
        records.append(row)
    save(work, "return-only", records)


work = Path(sys.argv[1])
check_peaks(work)
source = work / "forest/undisturbed/h106"
idx = list(DATES).index(np.datetime64("1986-02-15"))
cases = ["cover-minus", "baseline", "cover-plus"]
colors = ["#ad531b", "#24465c", "#007969"]
text = "#142e3d"
fig, (left, right) = plt.subplots(
    1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [1.45, 1]}
)
fig.subplots_adjust(left=0.08, right=0.965, bottom=0.21, top=0.73, wspace=0.28)
fig.text(
    0.028,
    0.91,
    "Higher cover raises the peak in the final balance hour",
    color=text,
    fontsize=19,
    weight="bold",
)
fig.text(
    0.03,
    0.835,
    "Topanga   /   Undisturbed Hill 106   /   15 February 1986   /   64.7 mm rain   /   No direct storm runoff",
    color="#465e6b",
    fontsize=11,
)
for ax in (left, right):
    ax.spines[:].set_visible(False)
    ax.grid(axis="y", color="#dde6ea", zorder=0)
    ax.tick_params(length=0, colors=text, pad=7)
    ax.set_axisbelow(True)
    ax.set_ylabel("mm/h", rotation=0, labelpad=24, color=text)
left.set_title(
    "Hourly surface return in Forest", loc="left", color=text, weight="bold", pad=12
)
left.axvspan(23.5, 24.5, color="#ebf4f4")
for case, color in zip(cases, colors):
    raw = np.fromfile(source / case / "hour.bin", "<f4").reshape(len(DATES), 36)
    values = raw[idx, 12:].astype(float) * 1000
    left.plot(range(1, 25), values, color=color, linewidth=2)
    left.scatter(24, values[-1], color=color, s=36, edgecolor="white", zorder=5)
left.set(
    xlim=(0.5, 24.6),
    ylim=(0, 3.4),
    xticks=[1, 4, 8, 12, 16, 20, 24],
    xlabel="Balance hour",
)
left.annotate(
    "Unevaporated residue water\nreturns to the soil",
    xy=(23.82, 2.9),
    xytext=(6, 2.55),
    color=text,
    arrowprops={"arrowstyle": "->", "color": text},
)
right.set_title(
    "Peak by initial ground cover", loc="left", color=text, weight="bold", pad=12
)
data = (
    pd.read_csv(work / "events.csv")
    .query("hill==106 & year==1986 & day==46")
    .set_index("case")
)
for fixed, label, color, marker, line in [
    (False, "Original histories", "#24465c", "o", "-"),
    (True, "Fixed interception capacity", "#7c6989", "s", "--"),
]:
    names = ["fixed-" + s if fixed and s != "baseline" else s for s in cases]
    peaks = data.loc[names, "peak_mm_h"].to_numpy()
    assert np.array_equal(peaks.round(3), data.loc[names, "forest_peak_mm_h"].round(3))
    right.plot(
        range(3),
        peaks,
        color=color,
        marker=marker,
        markersize=6,
        linestyle=line,
        label=label,
    )
    if not fixed:
        for i, (peak, tint) in enumerate(zip(peaks, colors)):
            right.scatter(i, peak, s=70, color=tint, zorder=5, edgecolor="white")
            right.annotate(
                f"{peak:.3f}",
                (i, peak),
                xytext=(0, 11),
                textcoords="offset points",
                ha="center",
                color=tint,
                weight="bold",
            )
right.set(
    xlim=(-0.22, 2.22),
    ylim=(2.88, 3.09),
    xticks=[0, 1, 2],
    xticklabels=["89%", "90%", "91%"],
    xlabel="Rill and interrill cover",
)
right.legend(
    frameon=False, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.20), fontsize=9
)
fig.text(
    0.03,
    0.045,
    "Rust and Forest peaks agree to 0.001 mm/h.",
    color="#465e6b",
    fontsize=10,
)
fig.savefig(work / "hill106.png", dpi=145)
