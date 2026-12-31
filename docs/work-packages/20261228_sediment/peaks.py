"""Paired outlet maxima inside the archived Blackwood sediment windows."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from baseline import D7, HERE, S8, calendar, score, sha


def main(a, w, native, dest):
    q, loads, event, windows = score.observations()
    dates = score.DATES
    d7 = pd.read_csv(D7 / "d7a/daily.csv", index_col="date", parse_dates=True)
    assert (
        sha(native)
        == "229058a7d9748d276edd23296bb29e292abbc6085b0ba8eb7a5ebb8b9b3719e3"
    )
    f = pd.read_csv(native, index_col="date", parse_dates=True)
    assert f.index.equals(dates)
    np.testing.assert_allclose(f.volume_m3 / 86400, d7.F, rtol=1e-9)
    assert not d7.native_flag.loc[event[event > 0].index].any()
    series = {"F": f}
    cases = [
        ("D10", a / "base/blackwood/D-both"),
        ("D25", a / "D25/blackwood/D-both"),
        ("Rule", w / "blackwood"),
        ("S10", a / "standard/blackwood/S-both"),
        ("P10", a / "previous/blackwood/D-both"),
    ]
    for name, path in cases:
        root = path / "out/interchange"
        ebe = pd.read_parquet(root / "ebe_pw0.parquet")
        ch = pd.read_parquet(root / "chan.out.parquet")
        for frame in [ebe, ch]:
            calendar(frame, dates)
        assert (ch.Elmt_ID == 916).all() and (ebe.element_id == 916).all()
        np.testing.assert_array_equal(ch["Peak_Discharge (m^3/s)"], ebe.peak_runoff)
        series[name] = ebe.rename(
            columns={
                "runoff_volume": "volume_m3",
                "peak_runoff": "peak_m3_s",
                "sediment_yield": "export_kg",
            }
        )
    annual = pd.read_csv(S8 / "peaks.csv", index_col="date", parse_dates=True)
    clock = pd.read_csv(
        S8 / "calibration/peak-clock.csv", index_col="date", parse_dates=True
    )
    assert clock.loc[loads.index[0] : loads.index[-1], "time_of_day"].isna().all()
    rows = []
    for r in windows.itertuples():
        s = slice(r.start, r.end)
        gauge = q.loc[s, "mean_m3_s"]
        measured = annual.loc[s, "peak_m3_s"]
        assert len(measured) <= 1
        item = {
            "event": r.event,
            "start": r.start,
            "end": r.end,
            "observed_t": r.observed_kg / 1000,
            "obs_daily_m3_s": gauge.max(),
            "obs_daily_date": gauge.idxmax().date(),
            "obs_annual_peak_m3_s": measured.max(),
            "obs_peak_date": measured.idxmax().date() if len(measured) else None,
        }
        for key, frame in series.items():
            part = frame.loc[s]
            assert (part.peak_m3_s * 300 <= part.volume_m3).all()
            item.update(
                {
                    key + "_peak_m3_s": part.peak_m3_s.max(),
                    key + "_peak_date": part.peak_m3_s.idxmax().date(),
                    key + "_daily_m3_s": part.volume_m3.max() / 86400,
                    key + "_daily_date": part.volume_m3.idxmax().date(),
                    key + "_on_obs_peak_m3_s": part.at[measured.idxmax(), "peak_m3_s"]
                    if len(measured)
                    else None,
                    key + "_t": part.export_kg.sum() / 1000,
                }
            )
        rows.append(item)
    out = pd.DataFrame(rows)
    reference = pd.read_csv(
        HERE.parent / "20261223_blackwood_diagnosis/calibrated/sediment.csv",
        index_col="model",
    )
    np.testing.assert_allclose(
        out.F_t.sum(), reference.at["F", "sim_events_t"], rtol=1e-10
    )
    events = pd.read_csv(dest / "events.csv")
    checks = pd.read_csv(dest / "audit.csv", index_col="run")
    for key, path in cases:
        assert (
            sha(path / "out/interchange/ebe_pw0.parquet")
            == checks.at[key, "outlet_sha256"]
        )
        np.testing.assert_allclose(
            out[key + "_t"], events[events.run == key].outlet_t, rtol=1e-10
        )
    summaries = []
    for key in series:
        p = out[key + "_peak_m3_s"]
        m = out[key + "_daily_m3_s"]
        above = p > out.F_peak_m3_s
        summaries.append(
            {
                "run": key,
                "median_peak_m3_s": p.median(),
                "mean_peak_m3_s": p.mean(),
                "mean_without_oct82_m3_s": p[out.event != 7].mean(),
                "higher_than_F": above.sum(),
                "median_ratio_to_F": (p / out.F_peak_m3_s).median(),
                "lower_mass_than_F": (out[key + "_t"] < out.F_t).sum(),
                "higher_peak_lower_mass": (above & (out[key + "_t"] < out.F_t)).sum(),
                "mean_daily_max_m3_s": m.mean(),
                "daily_max_mae_m3_s": (m - out.obs_daily_m3_s).abs().mean(),
                "annual_peak_windows": out.obs_peak_date.notna().sum(),
                "annual_window_mae_m3_s": (p - out.obs_annual_peak_m3_s).abs().mean(),
                "annual_same_day_mae_m3_s": (
                    out[key + "_on_obs_peak_m3_s"] - out.obs_annual_peak_m3_s
                )
                .abs()
                .mean(),
            }
        )
    pd.DataFrame(summaries).to_csv(
        dest / "peak_summary.csv", index=False, float_format="%.12g"
    )
    out.to_csv(dest / "peaks.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
