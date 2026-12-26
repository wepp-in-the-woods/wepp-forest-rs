"""Paired calendar-month resampling of held-out errors, fixed fitted models."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd


def compare(split, metric, date, control, candidate, delta):
    blocks = (
        pd.DataFrame({"count": 1, "delta": delta})
        .groupby(date.dt.to_period("M"))
        .sum()
        .to_numpy()
    )
    idx = np.random.default_rng(20261225).choice(len(blocks), (10000, len(blocks)))
    n, total = blocks[idx].sum(axis=1).T
    lo, hi = np.quantile(total / n, [0.025, 0.975])
    return {
        "split": split,
        "metric": metric,
        "control": control,
        "candidate": candidate,
        "n": len(delta),
        "difference": delta.mean(),
        "lower": lo,
        "upper": hi,
    }


def main(tmp):
    x = pd.read_csv(tmp / "hourly.csv", parse_dates=["day"])
    x = x[x.p01m.gt(0) & x.tmpc.between(-3, 5) & x.forest_snow.notna()]
    y = x[x.phase.notna()]
    rows = []
    for a, b in [
        ("forest", "daylight"),
        ("three_day", "daylight"),
        ("daylight", "solar"),
        ("daylight", "stretched"),
    ]:
        rows.append(
            compare(
                "airport",
                "air_mae_c",
                x.day,
                a,
                b,
                abs(x[b] - x.tmpc) - abs(x[a] - x.tmpc),
            )
        )
        delta = ((y[b + "_snow"] >= 0.5) == y.phase).astype(int) - (
            (y[a + "_snow"] >= 0.5) == y.phase
        ).astype(int)
        rows.append(compare("airport", "phase_accuracy", y.day, a, b, delta))
    x = pd.read_csv(tmp / "radiometers.csv", parse_dates=["day"])
    wet = x[x.amount > 0]
    for sample, b in [
        ("sensor_wet", wet),
        ("sensor_transition", wet[wet.tmpc.between(-3, 5)]),
    ]:
        for key in ["solar", "grid"]:
            delta = abs(b[key] - b.tmpc) - abs(b.daylight - b.tmpc)
            rows.append(compare(sample, "air_mae_c", b.day, "daylight", key, delta))
    x = pd.read_csv(tmp / "forecasts.csv", parse_dates=["day"])
    for split, z in x.groupby("split"):
        for key in ["equivalent_hours", "fraction30", "wet_hours"]:
            z = z.assign(error=abs(z[key + "_hat"] - z[key]))
            table = z.pivot(
                index=["site", "day"], columns="method", values="error"
            ).reset_index()
            assert table.notna().all().all()
            for a, b in [
                ("month", "daylight"),
                ("month", "temperature"),
                ("temperature", "solar"),
                ("temperature", "grid"),
                ("month", "solar"),
                ("month", "grid"),
            ]:
                rows.append(
                    compare(split, key + "_mae", table.day, a, b, table[b] - table[a])
                )
    pd.DataFrame(rows).to_csv(tmp / "paired.csv", index=False, float_format="%.8g")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
