"""Manual S8 event screen and S7 roughness comparison, separate from selection."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
import score
from roughness import CONTROL, TRIALS, sha


def measured_peaks():
    peaks = pd.read_csv(score.S8 / "peaks.csv", parse_dates=["date"])
    clock = pd.read_csv(Path(__file__).with_name("peak-clock.csv"))
    assert np.array_equal(clock.water_year, peaks.water_year)
    assert np.array_equal(pd.to_datetime(clock.date), peaks.date)
    timed = clock.time_of_day.notna()
    peaks["source_date"] = clock.date
    stamp = pd.to_datetime(clock.date[timed] + "T" + clock.time_of_day[timed], utc=True)
    peaks.loc[timed, "date"] = (
        stamp.dt.tz_localize(None) - pd.Timedelta(hours=8)
    ).dt.normalize()
    return peaks


def observed_events(obs):
    selected = []
    for day in obs.sort_values(ascending=False, kind="stable").index:
        if all(abs((day - other).days) >= 7 for other in selected):
            selected.append(day)
            if len(selected) == 50:
                return pd.DatetimeIndex(selected)
    raise ValueError("Insufficient independent event windows")


def bias(sim, obs):
    return (sim.sum() / obs.sum() - 1) * 100


def peak_scores(sim, obs):
    return {
        "bias_pct": bias(sim, obs),
        "mae_m3_s": (sim - obs).abs().mean(),
        "median_ratio": (sim / obs).median(),
        "within_50": int((sim / obs).between(0.5, 1.5).sum()),
    }


def events(obs, dates, mean, peak):
    return pd.DataFrame(
        {
            "rank": range(1, len(dates) + 1),
            "date": dates,
            "observed_m3_s": obs.loc[dates].values,
            "same_day_m3_s": mean.loc[dates].values,
            "max_daily_pm1_m3_s": mean.rolling(3, center=True).max().loc[dates].values,
            "peak_on_date_m3_s": peak.loc[dates].values,
            "obs_7d_m3": obs.rolling(7, center=True).sum().loc[dates].values * 86400,
            "sim_7d_m3": mean.rolling(7, center=True).sum().loc[dates].values * 86400,
        }
    )


def annual(peak, measured, chan):
    data = measured.copy()
    data["same_day_m3_s"] = peak.loc[data.date].values
    data["same_day_time_s"] = chan.loc[data.date].values
    data["max_pm1_m3_s"] = peak.rolling(3, center=True).max().loc[data.date].values
    grouped = peak.groupby(peak.index.year + (peak.index.month >= 10))
    data["sim_max_date"] = data.water_year.map(grouped.idxmax())
    data["sim_max_m3_s"] = data.water_year.map(grouped.max())
    data["lag_days"] = (data.sim_max_date - data.date).dt.days
    assert data.notna().drop(columns=["flags"]).all().all()
    return data


def run(capture, out, labels):
    out.mkdir(parents=True, exist_ok=True)
    gauge, loads, event, windows = score.observations()
    obs = gauge.mean_m3_s
    dates = observed_events(obs)
    measured = measured_peaks()
    measured = measured.loc[measured.water_year.between(1983, 2025)]
    assert list(measured.water_year) == list(range(1983, 2026))
    center = pd.Timestamp("1997-01-01")
    ref = capture / "final" / CONTROL
    sweep = capture / "final-roughness"
    native = score.daily(capture / "native" / (CONTROL + ".csv"))
    base = score.daily(capture / "final" / (CONTROL + ".csv"))
    native_events = events(obs, dates, native.volume_m3 / 86400, native.peak_m3_s)
    flags = pd.read_csv(
        capture / "native" / (CONTROL + "-flags.csv"), parse_dates=["date"]
    )
    flagged = pd.Series(0, index=obs.index)
    flagged.loc[flagged.index.intersection(flags.date)] = 1
    checks, peaks, detail = [], [], [native_events.assign(model="260430", n=0.04)]
    for n in labels:
        key = "n" + n[-3:]
        work = ref if n == TRIALS[0] else sweep / key
        data = score.daily(sweep / (key + ".csv"))
        if n == TRIALS[0]:
            np.testing.assert_allclose(data, base, rtol=1e-14, atol=1e-14)
        mean = data.volume_m3 / 86400
        peak = data.peak_m3_s
        budget = pd.read_csv(work / "out/sediment_budget.csv")
        assert len(budget) == len(score.DATES)
        assert np.isfinite(budget.values).all()
        times = pq.read_table(work / "out/interchange/chan.out.parquet").to_pandas()
        assert len(times) == len(score.DATES) and (times.Elmt_ID == 916).all()
        times.index = score.DATES
        np.testing.assert_allclose(
            times.loc[score.START :, "Peak_Discharge (m^3/s)"], peak, rtol=1e-6
        )
        day_peak = times["Time (s)"]
        annual_peaks = annual(peak, measured, day_peak)
        peaks.append(annual_peaks.assign(n=n))
        flood = events(obs, dates, mean, peak)
        detail.append(flood.assign(model="S7", n=n))
        row = dict(
            n=n,
            **score.flow(mean, obs),
            channel_sha256=sha(work / "runs/pw0.chn"),
            daily_sha256=sha(sweep / (key + ".csv")),
            max_sediment_residual_kg=budget.residual_kg.abs().max(),
            max_water_residual_m3=budget.water_residual_m3.abs().max(),
            full_export_t=budget.outlet_kg.sum() / 1000,
            jan97_mean_m3_s=mean.at[center],
            jan97_peak_m3_s=peak.at[center],
            jan97_peak_time_s=day_peak.at[center],
            jan97_equiv_h=24 * mean.at[center] / peak.at[center],
            jan97_7d_m3=flood.iloc[0].sim_7d_m3,
            annual_date_pm1=int((annual_peaks.lag_days.abs() <= 1).sum()),
        )
        assert flood.iloc[0].date == center
        for k in (20, 50):
            a = flood.head(k)
            row[f"top{k}_max_daily_bias_pct"] = bias(
                a.max_daily_pm1_m3_s, a.observed_m3_s
            )
            row[f"top{k}_7d_bias_pct"] = bias(a.sim_7d_m3, a.obs_7d_m3)
            row[f"top{k}_7d_below_native"] = (
                a.sim_7d_m3 < native_events.head(k).sim_7d_m3
            ).sum()
        for kind in ("same_day", "max_pm1", "sim_max"):
            result = peak_scores(annual_peaks[kind + "_m3_s"], annual_peaks.peak_m3_s)
            row.update({kind + "_" + m: v for m, v in result.items()})
        row.update(
            score.sediment(data.export_kg.loc[: score.LOAD_END], loads, event, windows)[
                0
            ]
        )
        checks.append(row)
    all_events = pd.concat(detail, ignore_index=True)
    all_events["estimated_center"] = all_events.date.map(gauge.estimated)
    all_events["estimated_in_window"] = all_events.date.map(
        gauge.estimated.rolling(7, center=True).max().astype(bool)
    )
    all_events["native_flag_in_window"] = all_events.date.map(
        flagged.rolling(7, center=True).max().astype(bool)
    )
    assert all_events.notna().all().all()
    all_events.to_csv(out / "high-flow-events.csv", index=False)
    pd.concat(peaks).to_csv(out / "flood-peaks.csv", index=False)
    # Keep the first 50 non-overlapping windows for the aggregate
    # statistics. Annual peak windows are for individual comparisons.
    if TRIALS[0] in labels:
        ref_peaks = next(frame for frame in peaks if frame.n.iat[0] == TRIALS[0])
        centers = dict.fromkeys([*dates, *ref_peaks.date, *ref_peaks.sim_max_date])
        windows = pd.DataFrame({"date": list(centers)})
        windows["daily_rank"] = windows.date.map(dict(zip(dates, range(1, 51)))).astype(
            "Int64"
        )
        windows["observed_peak_wy"] = windows.date.map(
            ref_peaks.set_index("date").water_year
        ).astype("Int64")
        windows["s7_peak_wy"] = windows.date.map(
            ref_peaks.set_index("sim_max_date").water_year
        ).astype("Int64")
        windows.to_csv(out / "windows.csv", index=False)
    summary = pd.DataFrame(checks)
    summary.to_csv(out / "roughness.csv", index=False)
    print(
        summary[
            [
                "n",
                "nse",
                "kge",
                "jan97_peak_m3_s",
                "jan97_equiv_h",
                "jan97_7d_m3",
                "top20_7d_bias_pct",
                "max_pm1_mae_m3_s",
                "sim_max_mae_m3_s",
                "sim_t",
            ]
        ].to_string(index=False)
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--levels", nargs="+", choices=TRIALS, default=TRIALS)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    run(args.capture, args.destination, args.levels)
