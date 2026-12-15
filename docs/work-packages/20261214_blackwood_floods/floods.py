"""Read full HBP histories, net channel exchange and daily peak substitutions."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

base, work = map(Path, sys.argv[1:])
pkg = Path(__file__).resolve().parents[1]
out = work / "report"
out.mkdir(exist_ok=True)
days = pd.date_range("1980", "1992-12-31", name="date")
period = days[(days >= "1986-02-01") & (days <= "1986-03-31")]
obs = pd.read_csv(
    pkg / "20261214_blackwood_hydrology/observed.csv", index_col=0, parse_dates=True
).loc[period]
events = pd.read_csv(pkg / "20261214_blackwood_widths/events.csv").query(
    "widths=='fixed' and pa==19 and event in [22,23]"
)
assert len(events) == 2
replacement = []
largest = []
for i in range(1, 587):
    src = base / "rock25/runs"
    lines = (src / f"p{i}.slp").read_text().splitlines()
    width, elev = map(float, lines[2].split()[1:])
    assert int(lines[1]) == 1
    a = np.load(work / f"april/{i}/result.npz")
    old, r, g = a["old"], a["rust"], a["grid"]
    valid = np.isfinite(g[:, 2])
    idx = g[valid, 0].astype(int)
    m = r[:, 2].copy()
    m[idx] = g[valid, 2]
    ok = np.zeros(len(m), int)
    ok[idx] = 1
    rep = pd.DataFrame(
        {
            "april_kg": old[:, 2] * width,
            "rust_kg": r[:, 2] * width,
            "swapped_kg": m * width,
            "eligible": ok,
            "eligible_kg": ok * r[:, 2] * width,
        },
        index=days,
    )
    replacement.append(rep.loc[period])
    for k, name in enumerate(["q_mm", "peak_mm_h", "sed_kg_m"]):
        j = np.argmax(abs(r[:, k] - old[:, k]))
        largest.append(
            {
                "hill": i,
                "measure": name,
                "date": days[j],
                "april": old[j, k],
                "rust": r[j, k],
                "difference": r[j, k] - old[j, k],
                "april_sum": old[:, k].sum() if k != 1 else None,
                "rust_sum": r[:, k].sum() if k != 1 else None,
            }
        )
swap = sum(replacement)


def save(df, name):
    df.to_csv(out / f"{name}.csv", index=False, float_format="%.12g")


save(
    pd.DataFrame(largest).sort_values("difference", key=abs).groupby("measure").tail(1),
    "largest",
)
records = []
daily = []
for model in ["rock25", "k65", "k65M1"]:
    folder = work / model
    water = pd.read_csv(base / model / "hills.csv", index_col=0, parse_dates=True).loc[
        period
    ]
    route = pd.read_csv(folder / "release/routed/water_events.csv")
    assert (
        np.array_equal(route.year, days.year)
        and np.array_equal(route.day, days.dayofyear)
        and route.element.eq(892).all()
    )
    route.index = days
    route = route.loc[period, ["volume_m3", "peak_m3_s", "outlet_sediment_kg"]]
    p = pd.read_csv(folder / "passes.csv")
    assert len(p) == 586 * len(days)
    p = p.loc[(p.year == 1986) & p.day.isin(period.dayofyear)]
    assert (p.groupby("day").hill.nunique() == 586).all()
    p["suppliers"] = p.sediment_kg > 0
    inputs = p.groupby("day")[
        ["surface_m3", "lateral_m3", "baseflow_m3", "sediment_kg", "suppliers"]
    ].sum()
    assert np.array_equal(inputs.index, period.dayofyear)
    inputs.index = period
    if model == "rock25":
        channel = pd.read_csv(
            pkg / "20261214_blackwood_widths/budget19.csv",
            index_col=0,
            parse_dates=True,
        ).loc[period, ["hills_kg", "detached_kg", "deposited_kg"]]
    else:
        trace = pd.read_csv(
            folder / "trace/log", header=None, usecols=[0, 1, 2, 17, 19, 20]
        )
        trace = trace.loc[
            (trace[0] == 1986) & trace[1].isin(period.dayofyear)
        ].sort_values([1, 2])
        assert (trace.groupby(1)[2].nunique() == 306).all()
        channel = trace.groupby(1)[[17, 19, 20]].sum()
        channel.index = period
        channel.columns = ["hills_kg", "detached_kg", "deposited_kg"]
    d = pd.concat([obs, water, route, inputs, channel], axis=1)
    d["model"] = model
    d["sim_q"] = d.volume_m3 / 86400
    d["residual_kg"] = (
        d.outlet_sediment_kg - d.hills_kg - d.detached_kg + d.deposited_kg
    )
    assert np.allclose(d.sediment_kg, d.hills_kg, rtol=1e-6, atol=0.001)
    if model == "rock25":
        print("largest daily direct vs HBP", max(abs(swap.rust_kg - d.hills_kg)))
        d = d.join(swap)
    daily.append(d)
    for event in events.itertuples():
        x = d.loc[event.start : event.end]
        before = d.loc[pd.Timestamp(event.start) - pd.Timedelta(days=1)]
        assert np.isclose(event.obs_kg, x.sed.sum()) and not x.sed.isna().any()
        if model == "rock25":
            assert np.isclose(x.outlet_sediment_kg.sum(), event.export_kg)
        rec = {
            "model": model,
            "event": event.event,
            "estimated_days": x.estimated.sum(),
            "enter_swe": before.snow_water_mm,
            "exit_swe": x.snow_water_mm.iloc[-1],
            "enter_soil": before.soil_water_total_mm,
            "obs_q": x.q.mean(),
            "sim_q": x.sim_q.mean(),
            "flow_ratio": x.sim_q.mean() / x.q.mean(),
            "load_ratio": x.outlet_sediment_kg.sum() / x.sed.sum(),
            "obs_mg_l": 1000 * x.sed.sum() / (x.q.sum() * 86400),
            "sim_mg_l": 1000 * x.outlet_sediment_kg.sum() / x.volume_m3.sum(),
            "obs_peak_day": x.q.idxmax(),
            "sim_peak_day": x.sim_q.idxmax(),
            "obs_sed_day": x.sed.idxmax(),
            "sim_sed_day": x.outlet_sediment_kg.idxmax(),
            "max_daily_residual_kg": x.residual_kg.abs().max(),
        }
        for k in [
            "precipitation_mm",
            "liquid_input_mm",
            "runoff_mm",
            "surface_m3",
            "lateral_m3",
            "baseflow_m3",
            "hills_kg",
            "detached_kg",
            "deposited_kg",
            "outlet_sediment_kg",
            "sed",
            "april_kg",
            "rust_kg",
            "swapped_kg",
            "eligible",
            "eligible_kg",
        ]:
            if k in x:
                rec[k] = x[k].sum()
        records.append(rec)
save(pd.DataFrame(records), "events")
save(pd.concat(daily).reset_index(), "daily")
