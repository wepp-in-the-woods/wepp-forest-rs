"""Replay entire histories and check each date and daily source total."""

import io
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

root, previous, data = (Path(s).resolve() for s in sys.argv[1:4])
cells, feed = sys.argv[4:6]
folder = root / f"{feed}{cells}"
folder.mkdir(exist_ok=True)
dates = pd.date_range("2000", "2099-12-31")
ids = pd.read_csv(data / "cases.csv").representative.unique()


def run(i):
    ledger = folder / f"{i}.csv"
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
    env.update(
        LEDGER=str(ledger),
        FEED=feed,
        CELLS=cells,
        PEAK_TRIAL="aggregate" if feed == "uniform" else "hourly",
    )
    cmd = [
        root / "rust/target/release/wepp-forest-rs",
        "run",
        f"p{i}.run",
        "--output",
        "daily",
    ]
    if i in [60, 93, 42, 4, 20, 44]:
        cmd += ["--trace", *{93: ["89", "41"], 44: ["80", "197"]}.get(i, ["66", "102"])]
    with (folder / f"{i}.log").open("wb") as log:
        done = subprocess.run(
            cmd,
            env=env,
            cwd=data / "canonical/runs",
            stdout=subprocess.PIPE,
            stderr=log,
            check=False,
        )
    if done.returncode:
        print(i, (folder / f"{i}.log").read_text()[-350:], flush=True)
        return False
    day = pd.read_csv(io.BytesIO(done.stdout), float_precision="round_trip")
    x = pd.read_csv(ledger, float_precision="round_trip")
    assert np.array_equal(x.year, dates.year) and np.array_equal(x.j, dates.dayofyear)
    assert (
        np.array_equal(day.simulation_year, dates.year - 1999)
        and np.array_equal(day.julian_day, dates.dayofyear)
        and (day.ofe == 1).all()
    )
    if feed in ["day", "uniform", "tail"]:
        base = pd.read_parquet(
            previous
            / f"{i}"
            / ("aggregate.parquet" if feed == "uniform" else "hourly.parquet")
        )
        pd.testing.assert_frame_equal(base, day, check_exact=True)
    assert np.isfinite(x.to_numpy()).all()
    assert np.array_equal(x.day, day.sed_leave_kg_m)
    assert (
        x[
            [
                "peak",
                "travel_peak",
                "day",
                "no_rill",
                "no_inter",
                "travel",
                "byhour",
                "both",
            ]
        ]
        .min()
        .min()
        >= 0
    )
    np.testing.assert_allclose(
        x.generated_mm, day.runoff_mm, rtol=27 * np.finfo("f").eps
    )
    np.testing.assert_allclose(x.peak, day.peak_mm_h, rtol=4 * np.finfo("f").eps)
    x["melt_flag"] = day["melt"]
    x["width"] = day.rill_width_m
    x["error"] = day.precipitation_mm - day[
        [
            "qofe_mm",
            "lateral_flow_mm",
            "tile_mm",
            "transpiration_mm",
            "evaporation_mm",
            "deep_percolation_mm",
            "storage_change_mm",
            "winter_trace_mm",
        ]
    ].sum(axis=1)
    x.to_parquet(folder / f"{i}.parquet", index=False)
    ledger.unlink()
    print(i, "ok", flush=True)
    return True


with ProcessPoolExecutor(12) as pool:
    assert all(list(pool.map(run, list(map(int, sys.argv[6:])) or ids)))
