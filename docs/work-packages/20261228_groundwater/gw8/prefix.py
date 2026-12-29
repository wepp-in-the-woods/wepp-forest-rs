"""Build a common Rule record from the original GW1 local route and GW8 pilots."""

import sys
from pathlib import Path

import pandas as pd
from evaluate import SED, indicators, observed, patterns, save


def main(x, gw0, dest):
    dest.mkdir(exist_ok=True)
    obs = observed("Rule").loc["1982":"1992"]
    flow = obs.copy()
    load = pd.read_csv(
        SED / "fit/results/loads.csv", index_col="date", parse_dates=["date"]
    )
    mass = load[["observed", "F"]].copy() / 1000
    stats = []
    old = pd.read_parquet(gw0 / "full-Rule-local/checked.parquet")
    for k, out in [
        ("legacy", None),
        ("default", x / "short/d100/out"),
        ("earlier", x / "spill2/out"),
    ]:
        if out is not None and not (out / "groundwater.restart.json").exists():
            continue
        data = (
            old
            if out is None
            else pd.read_parquet(
                out / "interchange/gauge_groundwater.parquet"
            ).set_index("date")
        )
        data.index = pd.DatetimeIndex(data.index)
        g = obs.copy()
        g["q"] = data.gauge_m3 / 86400
        g["peak"] = data.gauge_peak_m3_s
        assert g.q.notna().all()
        flow[k] = g.q
        flow[k + "_peak"] = g.peak
        mass[k] = data["outlet_kg" if out is None else "sediment_kg"] / 1000
        stats.append(
            indicators(k, g)
            | {
                "window_t": mass[k][load.event > 0].sum(),
                "outside_t": mass[k][load.event == 0].sum(),
                "largest_t": mass[k].max(),
                "observed_window_t": mass.observed[load.event > 0].sum(),
                "observed_outside_t": mass.observed[load.event == 0].sum(),
            }
        )
    save(stats, dest / "discharge.csv")
    patterns.analyze(mass, dest)
    save(flow.reset_index(), dest / "daily.csv")
    save(mass.reset_index(), dest / "loads.csv")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
