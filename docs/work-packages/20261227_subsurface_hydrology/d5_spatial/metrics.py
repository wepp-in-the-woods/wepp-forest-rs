"""Check continuous-bin moments and save compact transport results."""

import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use("Agg")
from matplotlib import pyplot as plt

w = Path(sys.argv[1])
p = pd.read_csv(w / "probe.csv")
assert (p.dx * p.steps >= 2).all()
pulse = p.query("case=='pulse'").copy()
c = pulse.query("limited==0")
limit = 80 * c.dx + 1 / 12
difference = c.variance - limit
# Uniform averaging of the arrival phase contributes <= dt² / 6
# per cell (the exponential cascade gives a smaller value).
assert (difference > 0).all()
assert (difference <= 80 / c.dx / 6 / c.steps**2).all()
for _, group in c.groupby("dx"):
    assert (group.variance.diff().dropna() < 0).all()
legacy = pd.read_csv(w / "pulse.csv").rename(
    columns={
        "at_80h": "early",
        "stored_80h": "stored",
        "mean_h": "mean",
        "variance_h2": "variance",
    }
)
paired = c.merge(legacy, on=["dx", "steps"])
for key in ["early", "stored", "mean", "variance"]:
    np.testing.assert_allclose(
        paired[key + "_x"],
        paired[key + "_y"],
        rtol=0,
        atol=320**2 * (320 * paired.steps.max() + 160) * np.finfo(float).eps,
    )
assert (
    abs(pulse.early + pulse.stored - 1)
    < (320 * pulse.steps + 80 / pulse.dx) * np.finfo(float).eps
).all()
assert (
    abs(pulse.total - 1) < (320 * pulse.steps + 80 / pulse.dx) * np.finfo(float).eps
).all()
ref = pd.read_csv(w / "reference.csv")
assert (ref.error.diff().dropna() < 0).all()
assert (ref.increment.diff().dropna() < 0).all()
for k in ("smooth", "shock"):
    for _, x in p.query("case==@k and steps==120").groupby("limited"):
        assert (x.L1.diff().dropna() < 0).all()
for name in ["probe", "bounds", "shape", "reference", "ramp", "contacts"]:
    data = pd.read_csv(w / (name + ".csv"))
    if name == "bounds":
        for limited in [1, 2]:
            failed = data.query("limited==@limited and failed")
            assert set(failed.dt) == set(data.dt)
    data.to_csv(w / (name + "_summary.csv"), index=False, float_format="%.10g")
a = pd.read_csv(w / "shape.csv")
fig, axes = plt.subplots(
    2, 2, figsize=(11, 6), layout="constrained", sharex=True, sharey=True
)
for col, dx in enumerate([1, 0.5]):
    for ax, k, label in zip(
        axes[:, col],
        ["outlet", "cumulative"],
        ["Volume in hour (m³)", "Cumulative (m³)"],
    ):
        for m, color, ls, name in [
            (0, "#b46705", "-", "Cascade"),
            (1, "#00796b", "--", "Limited"),
        ]:
            r = a.query("method==@m and dx==@dx")
            if k == "outlet":
                ax.step(
                    r.hour, r[k], where="post", color=color, linestyle=ls, label=name
                )
            else:
                ax.plot(r.hour + 1, r[k], color=color, linestyle=ls, label=name)
        ax.plot(
            [50, 80, 80, 81, 81, 110] if k == "outlet" else [50, 80, 81, 110],
            [0, 0, 1, 1, 0, 0] if k == "outlet" else [0, 0, 1, 1],
            color="#252830",
            ls=":",
            label="Characteristics",
        )
        ax.set(xlim=(50, 110), ylim=(-0.03, 1.04))
        if col == 0:
            ax.set_ylabel(label)
    axes[0, col].set_title(f"{dx:g} m soil")
    axes[1, col].set_xlabel("Elapsed hours")
axes[0, 0].legend(loc="upper left")
fig.suptitle("80 m translation   |   One-hour input, 1 m/h, eight intervals per hour")
fig.savefig(w / "travel.png", dpi=130)
