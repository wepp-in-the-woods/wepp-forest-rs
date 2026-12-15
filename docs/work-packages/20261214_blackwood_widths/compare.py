"""Pair archived, corrected, native and diagnostic histories over identical dates."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

work, out = map(Path, sys.argv[1:])
prior = Path(__file__).resolve().parents[1] / "20261214_blackwood_channel"


def dated(path):
    return pd.read_csv(path, index_col="date", parse_dates=["date"])


d = dated(out / "daily.csv")
w = pd.read_csv(work / "blackwood_widths.csv", index_col="wepp_id")
old_r = pd.read_csv(prior / "reaches.csv")
new_r = pd.read_csv(out / "reaches.csv")
samples = []
rows = []
changes = []
pairs = pd.DataFrame(index=d.index)


def compare(which, pa, unit, left, right):
    assert d.index.equals(left.index) and left.index.equals(right.index)
    for period, mask in [
        ("history", d.index == d.index),
        ("validation", d.group != "unscored"),
        ("no_runoff", d.group == "no_runoff"),
    ]:
        a, b = left[mask], right[mask]
        delta = b - a
        date = delta.abs().idxmax()
        changes.append(
            {
                "comparison": which,
                "pa": pa,
                "quantity": unit,
                "period": period,
                "date": date.date(),
                "left": a[date],
                "right": b[date],
                "delta": delta[date],
                "left_total": a.sum() if unit != "peak_cms" else None,
                "right_total": b.sum() if unit != "peak_cms" else None,
                "abs_sum": delta.abs().sum(),
            }
        )


for pa in [19, 10]:
    old = d[f"archived_{pa}_kg"]
    routed = pd.read_csv(
        work / f"rust/t{pa}/routed/water_events.csv", float_precision="round_trip"
    )
    routed.index = d.index
    new = routed.outlet_sediment_kg
    native = pd.read_csv(
        work / f"forest/t{pa}/output/ebe_pw0.txt", sep=r"\s+", skiprows=9, header=None
    )
    assert native[10].eq(892).all()
    native.index = pd.to_datetime(
        {"day": native[0], "month": native[1], "year": native[2] + 1979}
    )
    assert native.index.equals(d.index)
    held = pd.read_csv(
        work / f"held_width/t{pa}/water_events.csv", float_precision="round_trip"
    )
    assert (
        (held.element == 892).all()
        and np.array_equal(held.year, d.index.year)
        and np.array_equal(held.day, d.index.dayofyear)
    )
    held.index = d.index
    assert (held >= 0).all().all() and np.isfinite(held.values).all()
    for file in ("chan.out", "chanwb.out"):
        assert (work / f"held_width/t{pa}" / file).read_bytes() == (
            work / f"rust/t{pa}/routed" / file
        ).read_bytes()
    np.testing.assert_allclose(held.volume_m3, d.fixed_q * 86400, rtol=1e-11, atol=0)
    assert np.array_equal(held.peak_m3_s, routed.peak_m3_s) and np.array_equal(
        held.volume_m3, routed.volume_m3
    )
    for unit, col, before, after in [
        ("kg", 6, old, new),
        ("m3", 4, d.archived_q * 86400, d.fixed_q * 86400),
        ("peak_cms", 5, d.archived_peak, d.fixed_peak),
    ]:
        assert np.isfinite(native[col]).all() and (native[col] >= 0).all()
        pairs[f"forest_{pa}_{unit}"] = native[col]
        compare("archived_to_fixed", pa, unit, before, after)
        compare("forest_to_rust", pa, unit, native[col], after)
    pairs[f"held_{pa}_kg"] = held.outlet_sediment_kg
    pairs[f"direct_{pa}_kg"] = new - held.outlet_sediment_kg
    compare("held_to_fixed", pa, "kg", held.outlet_sediment_kg, new)
    compare("archived_to_held", pa, "kg", old, held.outlet_sediment_kg)
    for folder, label, mass, widths, reach in [
        (prior, "archived", old, w.archived_wepp_m, old_r),
        (out, "fixed", new, w.rebuilt_wepp_m, new_r),
    ]:
        budget = dated(folder / f"budget{pa}.csv")
        assert d.index.equals(budget.index)
        np.testing.assert_allclose(budget.outlet_kg, mass, rtol=2e-11, atol=0)
        np.testing.assert_allclose(
            budget.hills_kg, d.rock25_hills_kg, rtol=2e-11, atol=0
        )
        sample = reach[reach.pa == pa].set_index("element")
        assert sample.index.equals(widths.index) and np.array_equal(
            sample.width_m, widths
        )
        for name, mask in [
            ("validation", d.group != "unscored"),
            ("no_runoff", d.group == "no_runoff"),
            ("floods", d.group == "floods"),
            ("may1", d.index == "1987-05-01"),
        ]:
            g = budget[mask]
            rows.append(
                dict(
                    widths=label,
                    pa=pa,
                    group=name,
                    days=len(g),
                    median_detaching=g.detaching.median(),
                    **g[
                        [
                            "lateral_m3",
                            "surface_m3",
                            "base_m3",
                            "local_m3",
                            "loss_m3",
                            "delta_m3",
                            "outlet_m3",
                            "hills_kg",
                            "detached_kg",
                            "deposited_kg",
                            "outlet_kg",
                            "residual_kg",
                        ]
                    ]
                    .sum()
                    .to_dict(),
                )
            )
        samples.append(
            sample[
                [
                    "pa",
                    "width_m",
                    "volume_m3",
                    "peak_cms",
                    "max_shear_psf",
                    "detached_kg",
                    "deposited_kg",
                    "export_kg",
                ]
            ]
            .assign(widths=label)
            .reset_index()
        )
for name, frame in [
    ("comparison", pd.DataFrame(changes)),
    ("sources", pd.DataFrame(rows)),
    ("pairs", pairs.reset_index()),
    ("may1", pd.concat(samples)),
]:
    frame.to_csv(out / f"{name}.csv", index=False, float_format="%.12g")
