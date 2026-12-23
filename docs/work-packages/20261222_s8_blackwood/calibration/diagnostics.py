"""Diagnose streamflow and sediment after the eight-case selection."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from floods import observed_events
from score import DATES, LOAD_END, daily, observations


def native_hills(root, dates):
    hills = np.zeros(len(DATES))
    lookup = {(day.year, day.day_of_year): i for i, day in enumerate(DATES)}
    for hill in range(1, 602):
        path = root / f"hills/{hill}/output/H{hill}.pass.dat"
        with path.open("rb") as f:
            for line in f:
                if line.startswith(b"EVENT "):
                    fields = line.split()
                    assert len(fields) == 23
                    i = lookup[int(fields[1]), int(fields[2])]
                    hills[i] += float(fields[7]) * sum(map(float, fields[15:20]))
    return pd.Series(hills, index=DATES).loc[dates]


def budget(folder, dates):
    data = pd.read_csv(folder / "out/sediment_budget.csv")
    assert (data.year == DATES.year).all() and (data.day == DATES.day_of_year).all()
    data.index = DATES
    gain = data.closing_suspended_kg - data.opening_suspended_kg
    data["stored_kg"] = data.deposited_kg - data.released_kg + gain
    np.testing.assert_allclose(
        data.hills_kg + data.detached_kg - data.stored_kg,
        data.outlet_kg,
        rtol=1e-10,
        atol=1e-7,
    )
    return data.loc[
        dates, ["hills_kg", "detached_kg", "deposited_kg", "released_kg", "stored_kg"]
    ]


def evaluate(root, dest):
    obs, suspended, event, _ = observations()
    dates = observed_events(obs.mean_m3_s)
    stamp = pd.Series(False, index=obs.index)
    for d in dates[:20]:
        stamp.loc[d - pd.Timedelta(days=3) : d + pd.Timedelta(days=3)] = True
    assert stamp.sum() == 140
    choices = pd.read_csv(dest / "selection.csv")
    rows, attribution = [], []
    index = suspended.index
    for row in choices[choices.objective == "joint"].itertuples():
        key = row.case
        native = row.model == "native"
        base = root / ("native" if native else "final")
        data = daily(base / (key + ".csv"))
        water = data.volume_m3
        sqerr = (water / 86400 - obs.mean_m3_s) ** 2
        for name, mask in [
            ("all", obs.mean_m3_s.notna()),
            ("20 weeks", stamp),
            ("rest", ~stamp),
            ("Oct–Dec", obs.index.month >= 10),
            ("Jan–Mar", obs.index.month <= 3),
            ("Apr–Jun", obs.index.month.isin([4, 5, 6])),
            ("Jul–Sep", obs.index.month.isin([7, 8, 9])),
            ("sediment dates", obs.index <= LOAD_END),
        ]:
            error = sqerr[mask]
            d = error.idxmax()
            attribution.append(
                {
                    "model": row.model,
                    "case": key,
                    "subset": name,
                    "days": len(error),
                    "obs_m3": (obs.mean_m3_s[mask] * 86400).sum(),
                    "simulated_m3": water[mask].sum(),
                    "error_share": error.sum() / sqerr.sum(),
                    "worst_date": d.date(),
                    "worst_obs_m3_s": obs.at[d, "mean_m3_s"],
                    "worst_sim_m3_s": water.at[d] / 86400,
                }
            )
        mass = data.loc[index, "export_kg"]
        if native:
            hills = native_hills(base / key, index)
            series = pd.DataFrame({"hills_kg": hills})
        else:
            series = budget(base / key, index)
        series["sim_kg"] = mass
        series["obs_kg"] = suspended
        series["obs_m3"] = obs.loc[index, "mean_m3_s"] * 86400
        series["sim_m3"] = water.loc[index]
        for name, part in [
            ("all", series),
            ("events", series[event != 0]),
            ("outside", series[event == 0]),
            *list(series.groupby(event))[1:],
        ]:
            sums = part.sum()
            rows.append(
                dict(
                    model=row.model,
                    case=key,
                    period=name,
                    days=len(part),
                    **sums,
                    outlet_less_hills_kg=sums.sim_kg - sums.hills_kg,
                    obs_mg_l=1000 * sums.obs_kg / sums.obs_m3,
                    sim_mg_l=1000 * sums.sim_kg / sums.sim_m3,
                    volume_ratio=sums.sim_m3 / sums.obs_m3,
                    mass_ratio=sums.sim_kg / sums.obs_kg,
                )
            )
    pd.DataFrame(attribution).to_csv(dest / "flow-errors.csv", index=False)
    pd.DataFrame(rows).to_csv(dest / "load-path.csv", index=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    evaluate(args.capture, args.destination)
