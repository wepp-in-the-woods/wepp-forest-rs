"""Collect hill and network conservation evidence and split the sediment response."""

import numpy as np
import pandas as pd
from histories import x

out = x / "assessment"
out.mkdir(exist_ok=True)
lookup = pd.read_csv(x / "lookup.csv")
changed = set(lookup[lookup.changed].hill)
assert len(changed) == 31


def save(rows, name):
    pd.DataFrame(rows).to_csv(out / (name + ".csv"), index=False, float_format="%.12g")


def main():
    totals = []
    hills = []
    routes = []
    sediment = []
    for case in ["A", "F", "C"]:
        table = pd.read_csv(x / f"{case}.ledger.csv")
        h = pd.read_parquet(x / f"{case}.hills.parquet")
        d = pd.read_csv(x / f"{case}.daily.csv", index_col="date", parse_dates=True)
        actual = "archive" if case == "A" else case
        network = pd.read_csv(x / f"{actual}.audit.csv")
        assert len(network) == 1 and len(h) == 16802 and h.index.equals(d.index)
        area = table.area_m2.sum()
        assert table.hill.tolist() == list(range(1, 602)) and table.ofes.sum() == 2335
        assert table.days.eq(16802).all()
        routes.append(network.assign(model=case))
        cols = [
            "hill",
            "area_m2",
            "ofes",
            "hbp",
            "wall_s",
            "cpu_s",
            "max_KiB",
            "surface_m3",
            "lateral_m3",
            "bottom_drainage_m3",
            "sediment_kg",
        ]
        hills.append(
            table[cols].assign(model=case, lookup_changed=table.hill.isin(changed))
        )
        record = {
            "model": case,
            "hill_days": table.days.sum(),
            "area_m2": area,
            "daily_input_max_kg": (d.hills_kg - h.sediment_kg).abs().max(),
            "daily_recharge_max_m3": (d.hill_recharge_m3 - h.bottom_drainage_m3)
            .abs()
            .max(),
            "shallow_max_m3": d.shallow_residual_m3.abs().max(),
            "last_shallow_m3": d.closing_shallow_m3.iloc[-1],
            "last_queue_m3": d.closing_spill_m3.iloc[-1],
            "last_soil_mm": h.SoilWaterTotal.iloc[-1],
            "last_swe_mm": h["Snow-Water"].iloc[-1],
        }
        for k in ["surface", "soil", "link", "lateral", "hill"]:
            record[k + "_peak_m3"] = table[k + "_max_m3"].max()
            record[k + "_drift_m3"] = table[k + "_drift_m3"].sum()
        if case != "A":
            record["negative_ice_count"] = table.negative_ice_count.sum()
            record["minimum_ice_mm"] = table.minimum_ice_mm.min()
        if case != "F":
            record.update(
                pack_hours=table.hours.sum(),
                max_mass_m=table.max_mass_m.max(),
                max_energy_m=table.max_heat_m.max(),
                last_pending_mm=h.pending_mm.iloc[-1],
                omitted_mm=h.omitted_mm.sum(),
            )
        for k in ["Ep", "Es", "Er"]:
            record[k + "_negative"] = table[k + "_negative"].sum()
            record[k + "_negative_mm"] = table[k + "_negative_m3"].sum() * 1000 / area
        totals.append(record)
        obs = pd.read_csv(out / "loads.csv", index_col="date", parse_dates=True)
        for label, dates in [
            ("full", d.index),
            ("sample", obs.index),
            ("storms", obs[obs.event > 0].index),
            ("outside", obs[obs.event == 0].index),
        ]:
            w = d.loc[dates]
            cols = [
                "hills_kg",
                "detached_kg",
                "deposited_kg",
                "released_kg",
                "bed_change_kg",
                "susp_change_kg",
                "outlet_kg",
            ]
            error = (
                w.hills_kg
                + w.detached_kg
                - w.bed_change_kg
                - w.susp_change_kg
                - w.outlet_kg
            )
            # Bound loss of precision in two sums over all reaches, including
            # subtraction of successive stocks. Report actual discrepancies.
            count = network.reach_days.iloc[0] // len(d)
            gamma = count * np.finfo(float).eps / (1 - count * np.finfo(float).eps)
            scale = w[
                [
                    "bed_kg",
                    "opening_bed_kg",
                    "hills_kg",
                    "detached_kg",
                    "deposited_kg",
                    "released_kg",
                    "outlet_kg",
                    "opening_suspended_kg",
                    "closing_suspended_kg",
                ]
            ].sum(axis=1)
            assert (error.abs() <= 2 * gamma * scale).all()
            # A closed inventory bound applies only to continuous windows.
            inventory = {}
            if label in ("full", "sample"):
                opening = w.opening_bed_kg.iloc[0] + w.opening_suspended_kg.iloc[0]
                available = opening + w.hills_kg.sum() + w.detached_kg.sum()
                assert w.outlet_kg.sum() <= available
                inventory = {
                    "opening_t": opening / 1000,
                    "available_t": available / 1000,
                }
            sediment.append(
                dict(
                    model=case,
                    period=label,
                    days=len(w),
                    **{k[:-3] + "_t": w[k].sum() / 1000 for k in cols},
                    residual_kg=error.sum(),
                    **inventory,
                )
            )
    f, c = hills[1:]
    assert (f.loc[~f.lookup_changed, "hbp"] == c.loc[~c.lookup_changed, "hbp"]).all()
    for key in ["surface_m3", "lateral_m3", "bottom_drainage_m3"]:
        np.testing.assert_array_equal(f[key], c[key])
    save(pd.concat(routes), "routes")
    save(totals, "closure")
    save(pd.concat(hills), "hills")
    save(sediment, "sources")


if __name__ == "__main__":
    assert __debug__
    main()
