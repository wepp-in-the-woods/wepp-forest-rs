"""Seven-day MC4 summaries at each internal time step, outlet 916."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CENTERS = {
    "jan97": "1997-01-01",
    "dec05": "2005-12-31",
    "jan17": "2017-01-08",
    "apr18": "2018-04-07",
    "oct21": "2021-10-24",
}
STEPS = [600, 300, 150, 60, 30, 15, 5]


def metrics(folder, center):
    d = pd.Timestamp(center)
    start = d - pd.Timedelta(days=3)
    stop = d + pd.Timedelta(days=4)
    data = pd.read_csv(folder / "days.csv")
    data.index = pd.to_datetime(data.year.astype(str), format="%Y") + pd.to_timedelta(
        data.day - 1, unit="D"
    )
    assert data.index.is_unique and data.index.is_monotonic_increasing
    daily = data.loc[(data.index >= start) & (data.index < stop)]
    assert len(daily) == 7
    step = int(daily.step.iat[0])
    n = 86400 // step
    first = data.index.get_loc(start) * n
    # Read the common opening point from the preceding interval.
    values = pd.read_csv(folder / "flow.csv", skiprows=range(1, first), nrows=1 + 7 * n)
    assert len(values) == 1 + 7 * n and values.end_s.iloc[0] == 86400
    q = values.outlet_m3_s.to_numpy().astype(np.float32).astype(np.float64)
    assert np.isfinite(q).all() and q.min() >= 0
    local = values.external_m3_s.to_numpy()[1:]
    # Integrate each linear segment and its first moment. Inflows
    # are rectangular pulses in their original ten-minute bins.
    center_s = (np.arange(len(local)) + 0.5) * step
    mean = (q[1:] + q[:-1]) * 0.5
    centroid = np.dot(mean, center_s) / mean.sum() + step * (q[-1] - q[0]) / (
        12 * mean.sum()
    )
    entry = np.dot(local, center_s) / local.sum()
    volume = mean.sum() * step
    np.testing.assert_allclose(volume, daily.volume_m3.sum(), rtol=1.0e-7)
    # Reconstruct network inventory with each actual midnight as anchor.
    # Integrate constant sources and linearly varying outlet within the step.
    # The exchange trace precedes curtailment. The daily check below includes
    # actual curtailed withdrawals and rounding at the reach boundaries.
    exchange = values.exchange_m3_s.to_numpy()[1:]
    change = (local + exchange - mean).reshape(7, n) * step
    opening = daily.opening_m3.to_numpy()[:, None]
    close = opening + change.cumsum(axis=1)
    reconstructed_error = close[:, -1] + daily.limited_m3 - daily.closing_m3
    np.testing.assert_allclose(
        reconstructed_error,
        daily.residual_m3,
        rtol=0,
        atol=np.finfo(float).eps * n * (daily.volume_m3.max() + opening.max()),
    )
    average = (close - 0.5 * change).mean() + step * (q[-1] - q[0]) / (
        12 * len(change.ravel())
    )
    peak = daily.loc[d]
    return {
        "step_s": step,
        "peak_m3_s": peak.peak_m3_s,
        "peak_s": int(peak.peak_time_s),
        "mean_m3_s": peak.volume_m3 / 86400,
        "max_7d_m3_s": q.max(),
        "time_7d_s": (q.argmax() - 3 * n) * step,
        "volume_m3": volume,
        "equivalent_h": peak.volume_m3 / 3600 / peak.peak_m3_s,
        "centroid_from_inflow_min": (centroid - entry) / 60,
        "average_stock_m3": average,
        "stock_over_discharge_min": average / (volume / (7 * 86400)) / 60,
        "max_daily_stock_error_m3": abs(reconstructed_error).max(),
        "source_m3": daily.external_m3.sum(),
        "source_peak_m3_s": local.max(),
        "required_exchange_m3": daily.requested_exchange_m3.sum(),
        "curtailed_loss_m3": daily.limited_m3.sum(),
        "stock_change_m3": daily.closing_m3.iat[-1] - daily.opening_m3.iat[0],
        "residual_m3": daily.residual_m3.sum(),
        "worst_daily_abs_m3": daily.residual_m3.abs().max(),
        "center_day_negative_c3_pct": 100 * peak.negative_c3 / peak.samples,
        "center_day_limited_pct": 100 * peak.capped / peak.samples,
        "center_day_short_pct": 100 * peak.short / peak.samples,
        "cells_per_active_reach": peak.cells / peak.samples,
    }


def run(capture, dest, events):
    rows = []
    for event in events:
        center = CENTERS[event]
        for name in ("040", "100", "same"):
            for step in STEPS:
                folder = capture / "results" / event / f"{name}-{step}"
                result = metrics(folder, center)
                assert result["step_s"] == step
                rows.append(
                    dict(
                        event=event,
                        day=center,
                        n=0.04 if name == "040" else 0.1,
                        history_n=0.1 if name == "100" else 0.04,
                        **result,
                    )
                )
    frame = pd.DataFrame(rows)
    for _, group in frame.groupby("event"):
        np.testing.assert_allclose(
            group.source_m3, group.source_m3.iat[0], rtol=1.0e-12
        )
        for _, trial in group.groupby("history_n"):
            np.testing.assert_allclose(
                trial.required_exchange_m3,
                trial.required_exchange_m3.iat[0],
                rtol=1.0e-10,
            )
    frame.to_csv(dest / "timesteps.csv", index=False)
    print(
        frame.query("event=='jan97' and n==history_n")[
            [
                "step_s",
                "n",
                "peak_m3_s",
                "peak_s",
                "centroid_from_inflow_min",
                "center_day_limited_pct",
                "center_day_short_pct",
                "curtailed_loss_m3",
            ]
        ]
        .round(3)
        .to_string(index=False)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--events", nargs="+", choices=CENTERS, default=list(CENTERS))
    args = parser.parse_args()
    run(args.capture, args.destination, args.events)
