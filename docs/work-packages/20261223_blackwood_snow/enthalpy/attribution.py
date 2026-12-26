"""Decompose differences in liquid delivery on trial weather and entering ice."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from measure_heat import CODES, DATES, HERE, MAIN, SITES, ledger

# isort: split
from measure_load import EVAL


def station(work, site):
    folder = work / "thermal" / str(site) / ("D-" + MAIN) / "zero-audit"
    climate = pd.read_parquet(folder / "daily.cli.parquet")
    assert np.array_equal(climate.year, DATES.year) and np.array_equal(
        climate.day_of_month, DATES.day
    )
    gate = (climate.tmax_c.astype("f4") + climate.tmin_c.astype("f4")) >= 0
    a = ledger(folder, "hours", 16, {})
    t = ledger(folder, "temperature", 11, {})
    dates = CODES.get_indexer(a[:, 0, 0])
    # Same-hour positive supply with the archived opening-ice cap.
    positive = np.minimum(a[:, :, 4], np.maximum(0, t[:, :, 3] + t[:, :, 5]))
    enabled = positive * gate.to_numpy()[dates, None]
    table = pd.read_parquet(work / f"{site}-{MAIN}.parquet")
    base = table.creep_zero
    trial = table.thermal_zero

    def daily(value):
        return pd.Series(1000 * value.sum(axis=1), index=DATES[dates]).reindex(
            DATES, fill_value=0.0
        )

    old = daily(enabled)
    no_gate = daily(positive)
    z = pd.DataFrame(
        {
            "rain": trial.rain - base.rain,
            "exposure": old - base.melt_mm,
            "gate": no_gate - old,
            "phase_energy": trial.melt_mm - no_gate,
            "refreeze": -trial.frozen,
        }
    )
    z["release"] = trial.r - base.r
    err = z.iloc[:, :5].sum(axis=1) - z.release
    assert (abs(err) <= np.finfo("f4").eps * (trial.r + base.r)).all()
    z["residual"] = err
    z["site"] = site
    z["month"] = DATES.month
    z["weather"] = np.select(
        [(trial.p == 0) & (base.p == 0), (trial.p > 0) & (base.p > 0)],
        ["dry", "wet"],
        default="different",
    )
    z = z.loc[EVAL]
    z["days"] = 1
    return z


if __name__ == "__main__":
    work = Path(sys.argv[1])
    z = pd.concat([station(work, s) for s in SITES.index])
    z.groupby(["site", "month", "weather"]).sum().to_csv(
        HERE / "attribution.csv", float_format="%.10g"
    )
