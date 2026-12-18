"""Read decoded intervals, physical Parquet and CSV reports. Run manually with pandas."""
from pathlib import Path
import sys

import numpy as np
import pandas as pd


def read(path):
    return pd.read_csv(path, float_precision="round_trip")


def sediment(folder):
    rows = read(folder / "bed_storage.csv")
    assert np.isfinite(rows).all().all() and (rows >= 0).all().all()
    rows = rows[rows.element == 0].set_index(["year", "day", "class"]).sort_index()
    assert rows.index.is_unique and (rows.groupby(level=[0, 1]).size() == 5).all()
    totals = pd.DataFrame(index=rows.index)
    totals["hills_kg"] = rows.local_hill_kg
    totals["fresh_kg"] = rows.fresh_kg
    for origin in ("hill", "channel"):
        def amount(name, source=origin):
            return rows[f"{name}_{source}_kg"]

        bed = amount("closing") - amount("opening")
        suspension = amount("closing_suspended") - amount("opening_suspended")
        supply = amount("in") + (rows.fresh_kg if origin == "channel" else 0)
        totals[origin + "_bed_error"] = (bed + amount("released") - amount("deposited")).abs()
        totals[origin + "_error"] = (supply - amount("out") - bed - suspension).abs()
        totals[origin + "_out_kg"] = amount("out")
        totals[origin + "_bed_change_kg"] = bed
        totals[origin + "_susp_change_kg"] = suspension
    for name in ("released", "deposited", "out"):
        totals[name + "_kg"] = rows[name + "_hill_kg"] + rows[name + "_channel_kg"]
    errors = totals.filter(like="_error")
    print(folder, "max class/source residual kg", errors.max().max())
    return totals.drop(columns=errors.columns).groupby(level=[0, 1]).sum()


def grand(folder, dt):
    d = folder / "examples/run-files/output"
    tables = d / "interchange"

    def table(name):
        return pd.read_parquet(tables / (name + ".parquet")).set_index(["year", "julian"])

    hill, water, peak, events = map(table, ("H.pass", "chanwb", "chan.out", "ebe_pw0"))
    steps = read(d / "sediment_steps.csv")
    budget = read(d / "sediment_budget.csv").set_index(["year", "day"])
    bins = read(d / "bins.csv")
    assert len(steps) == len(hill) * (86400 // dt)
    assert (steps.end_s.to_numpy().reshape(len(hill), -1) == np.arange(dt, 86401, dt)).all()
    daily = steps.groupby(["year", "day"])
    amount = daily.mean_m3_s.sum() * dt
    assert np.allclose(amount, events.runoff_volume, rtol=4*np.finfo("f").eps, atol=0)
    assert np.array_equal(peak["Peak_Discharge (m^3/s)"], events.peak_runoff)
    masses = daily[[f"class{i}_kg" for i in range(1, 6)]].sum().sum(axis=1)
    assert np.allclose(masses, events.sediment_yield, rtol=len(steps)*np.finfo(float).eps, atol=0)
    change = steps.opening_m3 + steps.supply_m3 - steps.closing_m3
    residual = (change - dt * steps.mean_m3_s).abs()
    print("max water residual step, day m3", residual.max(), budget.water_residual_m3.abs().max())
    assert hill.index.equals(events.index) and hill.index.equals(amount.index)
    assert hill.index.equals(budget.index) and hill.index.equals(water.index)
    history = sediment(d)
    assert history.index.equals(hill.index)
    assert np.allclose(history.out_kg, masses, rtol=len(steps)*np.finfo(float).eps, atol=0)
    assert np.allclose(history.hills_kg, budget.hills_kg, rtol=len(steps)*np.finfo(float).eps, atol=0)
    q = bins.loc[bins.m3.idxmax()]
    mean = steps.loc[steps.mean_m3_s.idxmax()]
    key = events.peak_runoff.idxmax()
    result = dict(case=folder.name, dt_s=dt, hill_m3=hill.runvol.sum(),
                  hill_kg=budget.hills_kg.sum(), hbp_max_m3_s=q.m3/dt,
                  hbp_end_s=(q.day-1)*86400+q.end_s, mean_m3_s=mean.mean_m3_s,
                  mean_end_s=(mean.day-1)*86400+mean.end_s, peak_m3_s=events.peak_runoff.max(),
                  peak_s=(key[1]-1)*86400+peak.loc[key, "Time (s)"],
                  outlet_m3=events.runoff_volume.sum(), loss_m3=water["Loss (m^3)"].sum(),
                  outlet_kg=masses.sum())
    history["volume_m3"] = events.runoff_volume.to_numpy()
    history["loss_m3"] = water["Loss (m^3)"].to_numpy()
    history["peak_m3_s"] = events.peak_runoff.to_numpy()
    return result, history


def differences(label, a, b):
    assert a.index.equals(b.index) and a.columns.equals(b.columns)
    for field in a:
        x, y = a[field], b[field]
        key = (y-x).abs().idxmax()
        summarize = "max" if field == "peak_m3_s" else "sum"
        yield [label, field, *key, x[key], y[key], y[key]-x[key],
               x.agg(summarize), y.agg(summarize)]


def blackwood(root):
    data = sediment(root / "reports")
    outlet = read(root / "reports/water_events.csv").set_index(["year", "day"])
    assert len(data) == 2557 and data.index.equals(outlet.index)
    bins = read(root / "bins.csv.gz")
    daily = bins.groupby(["year", "day"])[["k1", "k2", "k3", "k4", "k5"]].sum()
    ledger = read(root / "reports/bed_storage.csv")
    network = ledger[ledger.element == 0].pivot(
        index=["year", "day"], columns="class", values="local_hill_kg"
    )
    assert daily.index.difference(network.index).empty
    delivered = daily.reindex(network.index, fill_value=0)
    print("max class delivery error kg", abs(delivered.values - network.values).max(axis=0))
    assert np.allclose(delivered.values, network.values, rtol=625*144*np.finfo(float).eps, atol=0)
    assert np.allclose(data.out_kg, outlet.outlet_sediment_kg, rtol=864*np.finfo(float).eps, atol=0)
    water = pd.read_csv(root / "reports/chanwb.out", sep=r"\s+").set_index(["Year", "Day"])
    assert data.index.equals(water.index)
    data["volume_m3"] = outlet.volume_m3
    data["loss_m3"] = water.Loss.to_numpy()
    data["peak_m3_s"] = outlet.peak_m3_s
    return data


if __name__ == "__main__":
    scratch, destination = map(Path, sys.argv[1:])
    comparisons, runs, series = [], [], {}
    for version, dt in [("issued", 600), ("before", 600), ("after", 600),
                        ("grid120/target/replay", 120), ("grid60/target/replay", 60),
                        ("grid120/target/hold", 120), ("grid120/target/wave", 120)]:
        for case in sorted((scratch / version).glob("*")):
            if case.name == "daily" or not case.is_dir():
                continue
            result, daily = grand(case, dt)
            runs.append(dict(version=version, **result))
            series[version, case.name] = daily
    for a, b in [("issued", "before"), ("before", "after")]:
        comparisons.extend(differences(a+"_"+b, series[a, "ordinary"], series[b, "ordinary"]))
    if (scratch / "b1").exists():
        comparisons.extend(differences("blackwood", blackwood(scratch / "b0"), blackwood(scratch / "b1")))
    pd.DataFrame(runs).to_csv(destination / "storms.csv", index=False, float_format="%.12g")
    fields = "pair quantity year julian earlier later change period_earlier period_later".split()
    pd.DataFrame(comparisons, columns=fields).to_csv(destination / "changes.csv", index=False, float_format="%.12g")
