"""Package ten-minute outlet reports for 108 flood windows."""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from floods import measured_peaks, observed_events
from roughness import CONTROL
from score import daily, observations

HERE = Path(__file__).resolve().parent
SERIES = ("Foriginal", "Roriginal", "F040", "R040", "R100")
STEPS = 144
DAY = pd.Timedelta(days=1)


def sampled(folder, key):
    base = folder / "profiles" / key
    if key.startswith("F"):
        path = base / "runs/chan.out"
        data = pd.read_csv(
            path,
            sep=r"\s+",
            header=None,
            skiprows=6,
            names=["year", "julian", "id", "channel", "sec", "q"],
        )
    else:
        path = base / "out/interchange/chan.out.parquet"
        data = pq.read_table(
            path,
            columns=["year", "julian", "Elmt_ID", "Time (s)", "Peak_Discharge (m^3/s)"],
        ).to_pandas()
        data.columns = ["year", "julian", "id", "sec", "q"]
    assert (data.id == 916).all()
    # Output mode 3 reports interval endpoints, omitting the entering
    # endpoint. A day with no peak may have just one mean-flow row.
    assert (data.sec.between(600, 86400) & (data.sec % 600 == 0)).all()
    time = (
        pd.to_datetime(data.year.astype(str), format="%Y")
        + pd.to_timedelta(data.julian - 1, unit="D")
        + pd.to_timedelta(data.sec, unit="s")
    )
    frame = pd.Series(data.q.to_numpy(), index=time)
    assert frame.index.is_unique and frame.index.is_monotonic_increasing
    return frame


def run(capture, dest):
    folder = capture / "roughness"
    obs = observations()[0]
    windows = pd.read_csv(dest / "windows.csv")
    drivers = pd.read_csv(capture / "final-roughness/drivers.csv")
    assert windows.date.equals(drivers.date)
    dates = pd.DatetimeIndex(windows.date)
    assert dates[:50].equals(observed_events(obs.mean_m3_s))
    peaks = measured_peaks().set_index("date")
    observed = pd.read_csv(
        capture / "continuous/observations.csv", parse_dates=["time"]
    ).set_index("time")
    coverage = pd.read_csv(HERE / "coverage.csv", index_col="event")
    assert not observed.reset_index().duplicated(["event", "time"]).any()
    modes = pd.read_csv(dest / "roughness.csv", dtype={"n": str})
    annual = pd.read_csv(dest / "flood-peaks.csv", dtype={"n": str})
    surface = pd.read_csv(
        capture / "final-roughness/arrivals.csv", parse_dates=["date"]
    )
    assert not surface.duplicated(["date", "interval_end_s"]).any()
    profiles = []
    for j, d in enumerate(dates):
        days = pd.date_range(d - 3 * DAY, d + 3 * DAY)
        overlap = days.intersection(peaks.index)
        peak = None
        if len(overlap):
            peak = [str(overlap[0].date()), float(peaks.at[overlap[0], "peak_m3_s"])]
        arrival = surface.loc[surface.date.isin(days)]
        assert np.array_equal(arrival.date, days.repeat(STEPS))
        assert np.array_equal(
            arrival.interval_end_s, np.tile(np.arange(1, STEPS + 1) * 600, 7)
        )
        key = str(d.date())
        rows = observed[observed.event == key]
        minutes = (rows.index - days[0]).total_seconds() / 60
        assert len(rows) == coverage.at[key, "samples"]
        samples = list(zip(minutes.tolist(), rows.q.round(6).tolist()))
        profiles.append(
            {
                "points": samples,
                "qualified": int(coverage.at[key, "qualified"]),
                "drivers": drivers.loc[j].filter(regex="^p(100|120)_").to_dict(),
                "surface": {
                    key: arrival[key].round(6).tolist() for key in ("p100_t0", CONTROL)
                },
                "estimated_samples": int(coverage.at[key, "estimated"]),
                "date": str(d.date()),
                "dates": days.strftime("%Y-%m-%d").tolist(),
                "usgs": obs.loc[days, "mean_m3_s"].tolist(),
                "peak": peak,
                "estimated": obs.loc[days, "estimated"].tolist(),
                "curves": {},
            }
        )
    jan = {}
    comparison = []
    for key in SERIES:
        variant = "p100_t0" if key.endswith("original") else CONTROL
        source = "native" if key.startswith("F") else "final"
        csv = (
            capture / "final-roughness/n100.csv"
            if key == "R100"
            else capture / source / (variant + ".csv")
        )
        frame = daily(csv)
        samples = sampled(folder, key)
        for p in profiles:
            days = pd.DatetimeIndex(p["dates"])
            times = pd.date_range(days[0], days[-1] + DAY, freq="10min")
            values = samples.reindex(times)
            missing = values.isna()
            if missing.any():
                # For any single-row day, use the reported daily mean.
                for d in days:
                    mask = (times > d) & (times <= d + DAY)
                    if missing[mask].any():
                        assert values[mask].count() == 1 and pd.notna(values[d + DAY])
                        values[mask] = values[d + DAY]
            assert np.isfinite(values).all() and (values >= 0).all()
            v = frame.loc[days]
            curve = observed.loc[observed.event == p["date"], "q"]
            if len(curve) and p["date"] in windows.date[:50].values:
                # Compare all records on the same 15-minute grid. Do not
                # interpolate missing observations or overweight 5 min records.
                ref = curve[(curve.index.minute % 15 == 0) & (curve.index.second == 0)]
                at = (ref.index - times[0]).total_seconds() / 600
                model = np.interp(at, np.arange(len(values)), values)
                delta = model - ref.to_numpy()
                # A permutation of the sampled rates preserves their histogram.
                # Sorting both lists minimizes squared error over all permutations.
                ranked = np.sort(model) - np.sort(ref.to_numpy())
                mean_error = delta.mean()
                comparison.append(
                    {
                        "date": p["date"],
                        "run": key,
                        "samples": len(ref),
                        "mean_abs_error": np.mean(abs(delta)),
                        "rms_error": np.mean(delta**2) ** 0.5,
                        "bias_m3_s": mean_error,
                        "minimum_permutation_rmse": np.sqrt(np.mean(ranked**2)),
                        "centered_rank_rmse": np.sqrt(
                            np.mean((ranked - mean_error) ** 2)
                        ),
                        "sampled_obs_peak": ref.max(),
                        "sampled_sim_peak": model.max(),
                        "obs_peak_at": ref.idxmax(),
                        "sim_peak_at": ref.index[model.argmax()],
                    }
                )
            if p["date"] == "1997-01-01":
                jan[key] = values
            p["curves"][key] = {
                "flow": values.round(6).tolist(),
                "means": (v.volume_m3 / 86400).tolist(),
                "peaks": v.peak_m3_s.tolist(),
            }
    pd.DataFrame(comparison).to_csv(dest / "sampled.csv", index=False)
    for key in ("p100_t0", CONTROL):
        jan["surface_" + key] = pd.Series(
            profiles[0]["surface"][key], index=jan["R040"].index[1:]
        )
    pd.DataFrame(jan).to_csv(dest / "jan1997-10min.csv", index_label="interval_end")
    data = {
        "windows": json.loads(windows.to_json(orient="records")),
        "profiles": profiles,
        "modes": modes.to_dict("records"),
        "floods": json.loads(annual.to_json(orient="records")),
    }
    template = (HERE / "viewer.html").read_text()
    head = template.split("<main>")[0].replace(
        "Streamflow calibration", "Floods and channel roughness"
    )
    axes = template[template.index("function axes(") : template.index("const year=")]
    body = (HERE / "flood-viewer.html").read_text()
    result = head + body.replace("/*AXES*/", axes).replace(
        "/*SERIES*/", json.dumps(data, separators=(",", ":"), allow_nan=False)
    )
    (dest / "floods.html").write_text(result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    run(args.capture, args.destination)
