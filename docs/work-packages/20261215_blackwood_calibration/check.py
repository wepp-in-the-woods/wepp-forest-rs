"""Recompute scores from daily values and compare the two channel geometries."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

work = Path(sys.argv[1])
report = work / "report"
inputs = pd.read_csv(work / "inputs.csv", index_col="date", parse_dates=["date"])
dates = inputs.index


def verify(mode, loads):
    """Use the day mask itself, independent of the start/end slices in scoring."""
    scores = pd.read_csv(report / f"{mode}_scores.csv")
    events = pd.read_csv(report / f"{mode}_events.csv")
    assert loads.index.equals(dates)
    assert set(loads.columns) == set(scores.trial)
    assert not scores.duplicated(["trial", "period"]).any()
    assert not events.duplicated(["trial", "event"]).any()
    assert len(events) == 36 * loads.shape[1] and len(scores) == 2 * loads.shape[1]
    for label, days in [
        ("fit", inputs.loc["1982":"1985"]),
        ("test", inputs.loc["1986":"1992-09-29"]),
    ]:
        block = loads.loc[days.index].copy()
        block["obs"] = days.obs_kg
        totals = block.sum()
        slow = block[(days.event == 0) & (days.surface_m3 == 0)].sum()
        by_event = block[days.event > 0].groupby(days.event).sum()
        ratios = by_event.div(by_event.obs, axis="index")
        with np.errstate(divide="ignore"):
            absolute = np.log(ratios).abs().median()
            cost = (
                absolute + np.log(totals / totals.obs).abs() + np.log(slow / slow.obs).abs()
            ) / 3
        rows = scores[scores.period == label].set_index("trial")
        for trial in loads:
            e = (
                events[(events.trial == trial) & (events.period == label)]
                .set_index("event")
                .sort_index()
            )
            hit = ratios[trial].between(0.5, 1.5)
            assert e.hit.equals(hit)
            assert hit.sum() == rows.loc[trial, "hits"]
            # Reports are rounded to twelve significant digits.
            np.testing.assert_allclose(e.sim_kg, by_event[trial], rtol=1e-11)
            np.testing.assert_allclose(e.obs_kg, by_event.obs, rtol=1e-11)
            np.testing.assert_allclose(
                rows.loc[trial, ["all_kg", "slow_kg", "objective"]].astype(float),
                [totals[trial], slow[trial], cost[trial]],
                rtol=1e-11,
            )
        if label == "fit":
            pick = cost[loads.columns].idxmin()
            if mode != "armoring":
                assert pick == (work / f"{mode}_selection.txt").read_text().splitlines()[0]
            print(mode, loads.shape[1], "verified, joint pick", pick)


series = {}
for mode, count in [("daily", 31), ("widths", 51), ("hourly", 4)]:
    data = pd.read_csv(work / f"{mode}_daily.csv", index_col="date", parse_dates=["date"])
    assert data.shape == (4749, count)
    verify(mode, data)
    series[mode] = data

# Confirm channel-specific assignments in both files, including equal-area reaches.
coef = pd.read_csv(report / "armoring_coefficients.csv", float_precision="round_trip")
arm = pd.DataFrame(index=dates)
order = np.argsort(coef.fixed_areaup_m2)
for field in coef.filter(regex="_K$"):
    key = field[:-2]
    path = work / "armor" / key
    values = coef[[field, key + "_Pa"]].values
    assert (np.diff(values[order, 0]) <= 0).all()
    assert (np.diff(values[order, 1]) >= 0).all()
    for file, start, step, i in [("pw0.chn", 12, 10, 1), ("pw0.sol", 3, 3, 6)]:
        lines = (path / "runs" / file).read_text().splitlines()
        pairs = [
            [float(t) for t in row.split()[i : i + 2]] for row in lines[start::step] if row.strip()
        ]
        np.testing.assert_array_equal(pairs, values)
    raw = pd.read_csv(path / "routed/water_events.csv", float_precision="round_trip")
    arm[key] = raw.outlet_sediment_kg.values
assert arm.shape == (4749, 18)
verify("armoring", arm)


def water(mode):
    x = pd.read_csv(work / mode / "k1_s19/routed/water_events.csv", float_precision="round_trip")
    x.index = dates
    return x[["volume_m3", "peak_m3_s"]]


def compare(trial, quantity, a, b):
    delta = b - a
    day = delta.abs().idxmax()
    return {
        "trial": trial,
        "quantity": quantity,
        "max_date": day.date(),
        "archived": a[day],
        "corrected": b[day],
        "delta": delta[day],
        "archived_total": a.sum() if quantity != "peak_m3_s" else None,
        "corrected_total": b.sum() if quantity != "peak_m3_s" else None,
    }


original, changed = water("daily"), water("widths")
assert water("hourly").equals(original)
rows = [compare("all", key, original[key], changed[key]) for key in original]
for trial in series["daily"]:
    rows.append(
        compare(trial, "outlet_sediment_kg", series["daily"][trial], series["widths"][trial])
    )
pd.DataFrame(rows).to_csv(report / "geometry.csv", index=False, float_format="%.12g")

parity = pd.read_csv(report / "parity_events.csv")
assert len(parity) == 108 and parity.forest_hit.equals(parity.rust_hit)
print("All daily Forest and Rust hit classifications agree")
