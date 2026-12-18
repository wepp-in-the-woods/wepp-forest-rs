"""Audit one full connected Grand Lake comparison including outlet step reports."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "20261218_hydrograph_routing"))
from audit import differences, read, sediment


def daily_tables(folder):
    d = folder / "watershed"
    summary = read(folder / "peaks.csv").set_index(["year", "day"])
    history = sediment(d)
    assert history.index.equals(summary.index)
    ebe = pd.read_parquet(d / "interchange/ebe_pw0.parquet").set_index(["year", "julian"])
    assert ebe.index.equals(summary.index)
    assert np.array_equal(ebe.peak_runoff.astype("f"), summary.peak_m3_s.astype("f"))
    daily = read(folder / "arrivals.csv").groupby(["year", "day"]).sum()
    network = read(d / "bed_storage.csv").query("element == 0").pivot(
        index=["year", "day"], columns="class", values="local_hill_kg")
    assert daily.index.difference(network.index).empty
    error = daily.reindex(network.index, fill_value=0).iloc[:, -5:].values - network.values
    print("max class delivery discrepancy kg", np.abs(error).max())
    return summary, history, ebe


def check(root, dt):
    folder = root / str(dt)
    d = folder / "watershed"
    summary, history, ebe = daily_tables(folder)
    # Read in whole days. The five class columns are accepted outlet transfers.
    count = 86400 // dt
    steps = []
    worst = 0.
    for frame in pd.read_csv(d / "sediment_steps.csv", chunksize=8*count,
                             float_precision="round_trip"):
        assert np.isfinite(frame).all().all()
        assert (frame.end_s.to_numpy().reshape(-1, count) == np.arange(dt, 86401, dt)).all()
        delta = frame.opening_m3 + frame.supply_m3 - frame.closing_m3
        worst = max(worst, (delta - dt*frame.mean_m3_s).abs().max())
        steps.append(frame.groupby(["year", "day"]).sum())
    step = pd.concat(steps)
    assert step.index.equals(history.index)
    mass = step[[f"class{i}_kg" for i in range(1, 6)]].sum(axis=1)
    np.testing.assert_allclose(step.mean_m3_s * dt, ebe.runoff_volume,
                               rtol=4*np.finfo("f").eps, atol=0)
    for total in [history.out_kg, ebe.sediment_yield]:
        np.testing.assert_allclose(mass, total, rtol=count*6*np.finfo(float).eps, atol=0)
    print("water residuals m3", worst, summary.water_residual_m3.abs().max())
    history["volume_m3"] = ebe.runoff_volume
    history["peak_m3_s"] = ebe.peak_runoff
    history["loss_m3"] = pd.read_parquet(d / "interchange/chanwb.parquet")["Loss (m^3)"].values
    return history


if __name__ == "__main__":
    root, dt, dest = sys.argv[1:]
    a, b = (check(Path(root), seconds) for seconds in (600, int(dt)))
    cols = "pair quantity year julian earlier later change period_earlier period_later".split()
    changes = differences(f"600_{dt}", a, b)
    pd.DataFrame(changes, columns=cols).to_csv(dest, index=False, float_format="%.12g")
