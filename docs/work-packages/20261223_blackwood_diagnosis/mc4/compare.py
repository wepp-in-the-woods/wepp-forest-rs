"""Compare water at common time support, including the archived five-second reference."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from network import histories, old, steps

sys.path.insert(0, str(old))
from summary import CENTERS


def gauge(obs, day):
    # Only integrate complete 30-minute blocks of USGS quarter-hour readings.
    times = pd.date_range(pd.Timestamp(day), periods=193, freq="15min")
    q = obs.loc[obs.event == day].set_index("time").q.reindex(times).to_numpy()
    return (q[:-1:2] + 2 * q[1::2] + q[2::2]) / 4


def measure(folder, event, method, step, observed):
    center = pd.Timestamp(CENTERS[event])
    days = pd.read_csv(folder / "days.csv")
    i = days.index[(days.year == center.year) & (days.day == center.day_of_year)].item()
    week = days.iloc[i - 3 : i + 4]
    assert len(week) == 7 and (days.step == step).all()
    n = 86400 // step
    first = (i - 3) * n
    f = pd.read_csv(
        folder / "flow.csv",
        skiprows=range(1, first),
        nrows=1 + 7 * n,
        converters={"outlet_m3_s": float},
    )
    assert len(f) == 1 + 7 * n and f.end_s.iloc[0] == 86400
    np.testing.assert_array_equal(
        f.end_s.to_numpy()[1:], np.tile(np.arange(1, n + 1) * step, 7)
    )
    q = f.outlet_m3_s.to_numpy()
    assert np.isfinite(q).all() and q.min() >= 0.0
    correction = 0.0
    if method == "route":
        # Exact linear segment means and first moments for accepted f32 endpoints.
        v = q.astype(np.float32).astype(float)
        q = (v[1:] + v[:-1]) / 2
        correction = step * (v[-1] - v[0]) / (12 * q.sum())
    else:
        q = q[1:]
    src = f.external_m3_s.to_numpy()[1:]
    exch = f.exchange_m3_s.to_numpy()[1:]
    np.testing.assert_allclose(
        q.reshape(7, n).sum(axis=1) * step, week.volume_m3, rtol=1e-12
    )
    np.testing.assert_allclose(
        src.reshape(7, n).sum(axis=1) * step, week.external_m3, rtol=1e-12
    )
    # Independent midnight-to-midnight balances including curtailed withdrawals.
    budget = (
        week.opening_m3
        + (src + exch - q).reshape(7, n).sum(axis=1) * step
        + week.limited_m3
        - week.closing_m3
    )
    scale = week.opening_m3 + week.external_m3 + abs(week.requested_exchange_m3)
    assert np.all(abs(budget - week.residual_m3) <= np.finfo(float).eps * n * scale)
    assert np.all(days.closing_m3 >= 0.0)
    np.testing.assert_array_equal(
        days.closing_m3.to_numpy()[:-1], days.opening_m3.to_numpy()[1:]
    )
    clocks = (np.arange(len(q)) + 0.5) * step
    lag = np.average(clocks, weights=q) + correction - np.average(clocks, weights=src)
    ten = q.reshape(-1, 600 // step).mean(axis=1)
    day = ten[432:576]
    two = ten[432:720].reshape(-1, 3).mean(axis=1)
    crest = day.max()
    record = {
        "step_s": step,
        "opening_m3": days.opening_m3.iat[0],
        "peak10": crest,
        "peak10_start_min": int(day.argmax() * 10),
        "peak10_week": ten.max(),
        "peak10_week_start_min": int((ten.argmax() - 432) * 10),
        "mean_day": day.mean(),
        "equivalent_h": 24 * day.mean() / crest,
        "after_midnight": ten[576],
        "rmse48_halfhour": np.sqrt(np.nanmean((two - observed) ** 2)),
        "valid_halfhours": int(np.isfinite(observed).sum()),
        "lag_min": lag / 60,
        "volume_m3": q.sum() * step,
        "external_m3": week.external_m3.sum(),
        "requested_m3": week.requested_exchange_m3.sum(),
        "limited_m3": week.limited_m3.sum(),
        "storage_change_m3": week.closing_m3.iat[-1] - week.opening_m3.iat[0],
        "week_residual_m3": week.residual_m3.sum(),
        "max_daily_abs_m3": days.residual_m3.abs().max(),
    }
    return (
        record,
        ten,
        src.reshape(-1, 600 // step).mean(axis=1),
        exch.reshape(-1, 600 // step).mean(axis=1),
    )


def compare(cal, out):
    observations = pd.read_csv(
        cal / "continuous/observations.csv", parse_dates=["time"]
    )
    records = []
    display = {}
    for event, date in CENTERS.items():
        observed = gauge(observations, date)
        lines = {}
        display[event] = {
            "date": date,
            "gauge": [round(v, 4) if np.isfinite(v) else None for v in observed],
            "lines": lines,
        }
        for h in histories:
            base = cal / "mc/results" / event / f"{h}-5"
            runs = [("route", 5, base)] + [
                (m, dt, out / event / f"{m}-{h}-{dt}")
                for dt in steps
                for m in ["route", "volume"]
            ]
            for method, step, folder in runs:
                row, ten, src, ex = measure(folder, event, method, step, observed)
                if step == 5:
                    ref, reference, fixed, requested = row, ten, src, ex
                assert ref["opening_m3"] == row["opening_m3"]
                np.testing.assert_allclose(src, fixed, atol=1e-13, rtol=1e-12)
                np.testing.assert_allclose(ex, requested, atol=1e-13, rtol=1e-12)
                rec = dict(
                    event=event,
                    history=h,
                    method=method,
                    **row,
                    peak_delta_pct=100 * (ten.max() / reference.max() - 1),
                    time_delta_min=row["peak10_week_start_min"]
                    - ref["peak10_week_start_min"],
                    lag_delta_min=row["lag_min"] - ref["lag_min"],
                    volume_delta_pct=100 * (row["volume_m3"] / ref["volume_m3"] - 1),
                    rmse10_ref=np.sqrt(np.mean((ten - reference) ** 2)),
                )
                records.append(rec)
                lines[f"{h}-{method}-{step}"] = dict(
                    **rec, q=ten[432:720].round(4).tolist()
                )
        print(event, flush=True)
    df = pd.DataFrame(records)
    df.to_csv(out / "floods.csv", index=False, float_format="%.12g")
    (out / "display.json").write_text(
        json.dumps(
            display, separators=(",", ":"), allow_nan=False, default=lambda v: v.item()
        )
    )
    print(
        df.query('history!="same"')
        .groupby(["method", "step_s"])[
            [
                "peak_delta_pct",
                "time_delta_min",
                "lag_delta_min",
                "volume_delta_pct",
                "max_daily_abs_m3",
            ]
        ]
        .agg(lambda x: abs(x).max())
        .round(6)
        .to_string()
    )


if __name__ == "__main__":
    compare(*map(Path, sys.argv[1:]))
