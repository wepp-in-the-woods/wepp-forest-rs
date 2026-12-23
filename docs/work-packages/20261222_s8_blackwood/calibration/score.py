"""Manual S8 calibration. Run with the project Python and the native and final CSV directories."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
S8 = HERE.parent
DATES = pd.date_range("1980-01-01", "2025-12-31")
START = "1982-01-01"
LOAD_END = "1992-09-29"
GRID = {
    f"p{rain}_t{int(-10 * temp)}" + ("_k65" if kcb == 0.65 else ""): (
        rain / 100,
        temp,
        kcb,
    )
    for rain, temp, kcb in [
        *((p, t, 0.95) for p in (100, 110, 120) for t in (0, -1.5)),
        (100, 0, 0.65),
        (120, -1.5, 0.65),
    ]
}
BASE = "p100_t0"
MODELS = {"native": "Fortran 260430", "rust": "Rust S7"}


def daily(path):
    frame = pd.read_csv(path, parse_dates=["date"], index_col="date")
    if not frame.index.equals(DATES):
        raise ValueError(f"Missing, duplicated or out-of-order dates in {path}")
    return frame.loc[START:]


def observations():
    gauge = daily(S8 / "daily.csv")
    assert gauge.mean_m3_s.notna().all() and (gauge.mean_m3_s >= 0).all()
    gauge["estimated"] = gauge.flow_flags.str.contains("ESTIMATED", na=False)
    loads = gauge.suspended_kg_day.dropna()
    assert loads.index.equals(pd.date_range(START, LOAD_END)) and (loads >= 0).all()
    windows = pd.read_csv(
        S8.parent / "20261214_blackwood_negative_sediment/windows.csv"
    )
    windows = windows.loc[
        windows.site == 10336660, ["event", "start", "end", "observed_kg"]
    ]
    assert list(windows.event) == list(range(1, 37))
    event = pd.Series(0, index=loads.index)
    for w in windows.itertuples():
        assert not event.loc[w.start : w.end].any()
        event.loc[w.start : w.end] = w.event
        np.testing.assert_allclose(
            loads.loc[w.start : w.end].sum(), w.observed_kg, rtol=1e-10
        )
    assert (event > 0).sum() == 282
    return gauge, loads, event, windows


def flow(sim, obs):
    x, y = np.asarray(sim, dtype=float), np.asarray(obs, dtype=float)
    ratio = x.mean() / y.mean()
    variability = x.std() / y.std()
    r = np.corrcoef(x, y)[0, 1]
    kge = 1 - np.linalg.norm([r - 1, variability - 1, ratio - 1])
    nse = 1 - np.sum((x - y) ** 2) / np.sum((y - y.mean()) ** 2)
    return {
        "nse": nse,
        "kge": kge,
        "joint": (nse + kge) / 2,
        "r": r,
        "sd_ratio": variability,
        "bias_pct": (ratio - 1) * 100,
        "mean_m3_s": x.mean(),
        "obs_m3_s": y.mean(),
        "rmse_m3_s": np.mean((x - y) ** 2) ** 0.5,
    }


def inputs(root, model, key):
    folder = "final" if model == "rust" else "native"
    path = root / folder / (key + ".csv")
    run = daily(path)
    cols = ["volume_m3", "peak_m3_s", "export_kg"]
    x = run[cols].to_numpy()
    if not (np.isfinite(x).all() and (x >= 0).all()):
        raise ValueError(f"Invalid outlet values in {path}")
    if model == "native":
        peaks = pd.read_csv(path.with_name(key + "-flags.csv"), parse_dates=["date"])
        flags = run.index.isin(peaks.date)
    else:
        # Consistency bound on a nonnegative, linear 600 s output interval.
        flags = (run.peak_m3_s * 300 > run.volume_m3).to_numpy()
    return (
        run.volume_m3 / 86400,
        run.export_kg.loc[:LOAD_END],
        flags,
        hashlib.sha256(path.read_bytes()).hexdigest(),
    )


def read_trials(source, cases, obs, loads):
    """Recompute with the archived daily series when the scratch runs are unavailable."""
    if source.is_dir():
        return {(m, k): inputs(source, m, k) for m in MODELS for k in cases}
    line = next(
        line
        for line in source.read_text().splitlines()
        if line.startswith("const data=")
    )
    data = json.loads(line.removeprefix("const data=").removesuffix(";"))
    np.testing.assert_array_equal(data["obs"], obs)
    np.testing.assert_array_equal(data["suspended"], loads)
    hashes = {(r["model"], r["case"]): r["sha256"] for r in data["scores"]}
    trials = {}
    for model in MODELS:
        for key in cases:
            series = data["series"][model][key]
            q = pd.Series(series["q"], index=obs.index)
            mass = pd.Series(series["kg"], index=loads.index)
            flags = np.zeros(len(q), dtype=bool)
            flags[series["flags"]] = True
            trials[model, key] = q, mass, flags, hashes[model, key]
    return trials


def select(rows):
    """No load, peak, monthly or sensitivity score participates in selection."""
    by = {
        name: max(rows, key=lambda row: (row[name], row[other]))["case"]
        for name, other in (("joint", "kge"), ("nse", "kge"), ("kge", "nse"))
    }
    return by


def sediment(sim, loads, event, windows):
    data = windows.copy()
    pred = sim.groupby(event).sum()
    obs = loads.groupby(event).sum()
    data["observed_kg"] = data.event.map(obs)
    data["modeled_kg"] = data.event.map(pred)
    data["ratio"] = data.modeled_kg / data.observed_kg
    data["band"] = np.select(
        [data.ratio < 0.5, data.ratio > 1.5], ["low", "high"], default="hit"
    )
    totals = {}
    for label, series in [("obs", obs), ("sim", pred)]:
        totals[label + "_t"] = series.sum() / 1000
        totals[label + "_events_t"] = series.drop(0).sum() / 1000
        totals[label + "_outside_t"] = series[0] / 1000
    for label in ("low", "hit", "high"):
        totals[label] = int((data.band == label).sum())
    totals["load_bias_pct"] = 100 * (sim.sum() / loads.sum() - 1)
    totals["event_bias_pct"] = 100 * (
        totals["sim_events_t"] / totals["obs_events_t"] - 1
    )
    return totals, data


def score(root, out, cases):
    out.mkdir(parents=True, exist_ok=True)
    gauge, loads, event, windows = observations()
    obs = gauge.mean_m3_s
    monthly = obs.resample("MS").mean()
    assert len(monthly) == 528
    inputs_by_case = read_trials(root, cases, obs, loads)
    common = ~np.logical_or.reduce([v[2] for v in inputs_by_case.values()])
    trials, years, all_events, choices = [], [], [], {}
    payload = {
        "obs": obs.tolist(),
        "suspended": loads.tolist(),
        "estimated": np.flatnonzero(gauge.estimated).tolist(),
        "event": event.tolist(),
        "models": MODELS,
        "series": {},
    }
    for model in MODELS:
        model_rows = []
        for key in cases:
            q, mass, flags, digest = inputs_by_case[model, key]
            settings = dict(zip(("precip_multiplier", "rain_snow_c", "kcb"), GRID[key]))
            row = dict(model=model, case=key, **settings, **flow(q, obs))
            for label, mask in [("no_est", ~gauge.estimated), ("common", common)]:
                result = flow(q[mask], obs[mask])
                row.update(
                    {label + "_" + metric: result[metric] for metric in ("nse", "kge")}
                )
            avg = q.resample("MS").mean()
            result = flow(avg, monthly)
            row.update(
                monthly_nse=result["nse"],
                monthly_kge=result["kge"],
                n_days=len(q),
                n_common=common.sum(),
                n_flags=flags.sum(),
                n_no_est=(~gauge.estimated).sum(),
                volume_m3=q.sum() * 86400,
                sha256=digest,
            )
            model_rows.append(row)
            for year, part in q.groupby(q.index.year):
                delta = part - obs.loc[part.index]
                worst = delta.abs().idxmax()
                years.append(
                    dict(
                        model=model,
                        case=key,
                        year=year,
                        **flow(part, obs.loc[part.index]),
                        worst_date=str(worst.date()),
                        worst_obs_m3_s=obs.at[worst],
                        worst_sim_m3_s=part.at[worst],
                    )
                )
        choices[model] = select(model_rows)
        payload["series"][model] = {}
        for row in model_rows:
            key = row["case"]
            q, mass, flags, _ = inputs_by_case[model, key]
            load_scores, detail = sediment(mass, loads, event, windows)
            row.update(load_scores)
            all_events.append(detail.assign(model=model, case=key))
            payload["series"][model][key] = {
                "q": q.tolist(),
                "kg": mass.tolist(),
                "flags": np.flatnonzero(flags).tolist(),
            }
        trials.extend(model_rows)
    scores = pd.DataFrame(trials)
    scores.to_csv(out / "scores.csv", index=False)
    pd.DataFrame(years).to_csv(out / "annual.csv", index=False)
    pd.concat(all_events).to_csv(out / "events.csv", index=False)
    winners = []
    for model, selected in choices.items():
        trial = scores[scores.model == model].set_index("case")
        for target, key in selected.items():
            entry = {"model": model, "objective": target, "case": key}
            for metric in ["nse", "kge", "joint"]:
                entry[metric] = trial.at[key, metric]
                entry["gain_" + metric] = entry[metric] - trial.at[BASE, metric]
            winners.append(entry)
    pd.DataFrame(winners).to_csv(out / "selection.csv", index=False)
    payload.update(scores=scores.to_dict("records"), choices=choices)
    template = HERE / "viewer.html"
    if template.is_file():
        data = json.dumps(payload, separators=(",", ":"), allow_nan=False)
        (out / "streamflow.html").write_text(
            template.read_text().replace("/*SERIES*/", data)
        )
    print(
        scores[
            [
                "model",
                "case",
                "nse",
                "kge",
                "joint",
                "bias_pct",
                "monthly_nse",
                "monthly_kge",
                "sim_t",
                "hit",
                "n_flags",
            ]
        ].to_string(index=False)
    )
    print(choices)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "capture", type=Path, help="scratch CSV root or archived streamflow.html"
    )
    parser.add_argument("destination", type=Path)
    parser.add_argument("--cases", nargs="+", choices=GRID, default=list(GRID))
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    if BASE not in args.cases or len(set(args.cases)) != len(args.cases):
        parser.error("Include p100_t0 and use each case at most once")
    score(args.capture, args.destination, [key for key in GRID if key in args.cases])
