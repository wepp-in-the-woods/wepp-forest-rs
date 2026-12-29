"""Verify scratch stress instrumentation against the unmodified GW7 output."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from channel import ANCHOR, TRIALS, parameters
from routes import DATES, save, score
from study import BASE, HERE, geometry, sha


def main(source, root, dest):
    x = geometry(source)
    network = pd.read_csv(HERE.parent / "spatial/network.csv")
    for a, b in [("width", "width_m"), ("length", "length_m"), ("element", "element")]:
        np.testing.assert_array_equal(x[a], network[b])
    x["mean_slope"] = network.mean_slope
    x["group"] = np.searchsorted([1e5, 1e6, 1e7], x.up, side="right")
    for name in TRIALS[:4]:
        k, c = parameters(x, name)
        x[name] = k * 1e6 if name.startswith("K") else c
    _, loads, ids, _ = score.observations()
    mask = DATES.isin(loads.index)
    results = []
    for name, base in [(BASE, source / BASE), (ANCHOR, root / ANCHOR)]:
        trace = root / ("trace_" + name)
        for file in [
            "sediment_budget.csv",
            *[
                "interchange/" + p + ".parquet"
                for p in [
                    "gauge_groundwater",
                    "reach_groundwater",
                    "gauge_interval",
                    "chanwb",
                    "sediment.channel.daily",
                ]
            ],
        ]:
            assert sha(trace / "out" / file) == sha(base / "out" / file), file
        arr = np.fromfile(trace / "exposure.bin", dtype="<f8").reshape(
            len(DATES), 315, 5
        )
        wet, hot, maximum, excess, fresh = arr.transpose(2, 0, 1)
        assert (
            np.isfinite(arr).all()
            and np.min(arr) >= 0
            and (wet <= 144).all()
            and (hot <= wet).all()
        )
        assert np.array_equal(hot > 0, maximum > 1)
        assert np.all((fresh == 0) | (hot > 0))
        np.testing.assert_allclose(
            fresh.sum(axis=1),
            pd.read_csv(base / "out/sediment_budget.csv", engine="pyarrow").detached_kg,
            rtol=1e-12,
            atol=1e-10,
        )
        folder = base / "out/interchange"
        d = pd.read_parquet(folder / "sediment.channel.daily.parquet")
        h = pd.read_parquet(
            folder / "reach_groundwater.parquet",
            columns=["hill_recharge_m3", "capacity_m3", "closing_spill_m3"],
        )
        for key in ["hill_recharge", "closing_spill"]:
            x[name + "_" + key + "_m3"] = (
                h[key + "_m3"].to_numpy().reshape(-1, 315).sum(axis=0)
            )
        x[name + "_capacity_m3"] = h.capacity_m3[:315].to_numpy()
        for key in ["bed_deposition", "bed_remobilization"]:
            values = d[key + "_kg"].to_numpy().reshape(-1, 315)
            if key == "bed_remobilization":
                assert np.all((values == 0) | (hot > 0))
            x[name + "_" + key + "_t"] = values[mask].sum(axis=0) / 1000
        for label, sel in [
            ("storm", ids > 0),
            ("other", ids == 0),
            ("floods", ids.isin([22, 23])),
        ]:
            ix = DATES.isin(ids[sel].index)
            prefix = name + "_" + label + "_"
            cols = {
                "wet_h": wet[ix].sum(0) / 6,
                "above_h": hot[ix].sum(0) / 6,
                "peak_ratio": maximum[ix].max(0),
                "excess_ratio_h": excess[ix].sum(0) / 6,
                "fresh_t": fresh[ix].sum(0) / 1000,
            }
            for key, series in cols.items():
                x[prefix + key] = series
            for group, part in x.groupby("group"):
                wet_h, above_h = [part[prefix + k].sum() for k in ["wet_h", "above_h"]]
                results.append(
                    {
                        "run": name,
                        "period": label,
                        "group": group,
                        "count": len(part),
                        "length_km": part.length.sum() / 1000,
                        "median_width_m": part.width.median(),
                        "median_slope": part.mean_slope.median(),
                        "wet_h": wet_h,
                        "above_h": above_h,
                        "pct_wet_above": 100 * above_h / wet_h,
                        "median_peak_ratio": part[prefix + "peak_ratio"].median(),
                        "fresh_t": part[prefix + "fresh_t"].sum(),
                        "excess_ratio_h": part[prefix + "excess_ratio_h"].sum(),
                    }
                )
    dest.mkdir(exist_ok=True)
    save(x, dest / "reaches.csv")
    save(pd.DataFrame(results), dest / "exposure.csv")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
