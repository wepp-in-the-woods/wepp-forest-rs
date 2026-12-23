"""Audit routed records and score paired changes on every observed Blackwood day."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from series import MODELS, SCORED, SPRING, TRIALS, histories, solver
from study import DAY, center, flow


def analyze(work, control, out):
    from audit import trial_outlet
    from floods import observed_events

    q = pd.read_csv(
        SPRING / "outlet.csv", parse_dates=["date"], index_col="date", engine="pyarrow"
    )[["obs", "F", "S", "D", "flag", "estimated"]]
    assert q.index.equals(SCORED)
    examples = pd.to_datetime(
        ["1997-01-01", "2005-05-19", "2010-10-24", "2016-10-16", "2021-10-24"]
    )
    peaks = {}
    for model, mode in [("S", "standard"), ("D", "distributed")]:
        v = pd.read_csv(
            control / "full" / (mode + ".csv"), parse_dates=["date"], index_col="date"
        )
        peaks[model] = v.loc[examples, "peak_m3_s"]
    runs = []
    for name in TRIALS:
        root = work / name
        mode = solver(name)
        assert "Exit status: 0" in (root / "full" / mode / "route.log").read_text()
        stats = trial_outlet(root, mode)
        stats["mode"] = name
        runs.append(stats)
        r = pd.read_csv(
            root / "full" / (mode + ".csv"),
            engine="pyarrow",
            parse_dates=["date"],
            index_col="date",
        )
        q[name] = r.loc[SCORED, "volume_m3"] / DAY
        peaks[name] = r.loc[examples, "peak_m3_s"]
    assert np.isfinite(q).all().all()
    q.to_csv(work / "outlet.csv", index_label="date")
    pd.DataFrame(runs).to_csv(out / "runs.csv", index=False)
    frames = histories(work, control, MODELS)
    spot = []
    for k, peak in peaks.items():
        part = (
            frames[k].loc[examples, ["surface", "lateral", "supply"]].add_suffix("_mm")
        )
        spot.append(
            part.assign(
                model=k,
                mean_m3_s=q[k],
                peak_m3_s=peak,
                observed_mean_m3_s=q.obs,
                estimated=q.estimated,
            )
        )
    pd.concat(spot).to_csv(
        out / "peak-examples.csv", index_label="date", float_format="%.12g"
    )
    spring = q[q.index.month.isin([4, 5, 6, 7])]
    events = []
    for label, candidates in [("annual", q.obs), ("Apr-Jul", spring.obs)]:
        dates = observed_events(candidates)
        for model in MODELS:
            events.append(
                pd.DataFrame(
                    {
                        "period": label,
                        "model": model,
                        "rank": range(1, len(dates) + 1),
                        "date": dates,
                        "observed_m3_s": q.obs.loc[dates].values,
                        "max_daily_pm1_m3_s": q[model]
                        .rolling(3, center=True)
                        .max()
                        .loc[dates]
                        .values,
                        "obs_7d_m3": q.obs.rolling(7, center=True)
                        .sum()
                        .loc[dates]
                        .values
                        * DAY,
                        "sim_7d_m3": q[model]
                        .rolling(7, center=True)
                        .sum()
                        .loc[dates]
                        .values
                        * DAY,
                    }
                )
            )
    flood = pd.concat(events, ignore_index=True)
    assert flood.notna().all().all()
    flood.to_csv(out / "events.csv", index=False, float_format="%.12g")
    summaries = []
    for n in (20, 50):
        for (period, model), v in flood[flood["rank"] <= n].groupby(
            ["period", "model"]
        ):
            summaries.append(
                {
                    "period": period,
                    "model": model,
                    "events": n,
                    "peak_daily_bias_pct": 100
                    * (v.max_daily_pm1_m3_s.sum() / v.observed_m3_s.sum() - 1),
                    "seven_day_bias_pct": 100
                    * (v.sim_7d_m3.sum() / v.obs_7d_m3.sum() - 1),
                }
            )
    pd.DataFrame(summaries).to_csv(
        out / "floods.csv", index=False, float_format="%.12g"
    )
    valid = ~(spring.flag | spring.estimated)
    periods = {
        "annual": q,
        "Apr-Jul": spring,
        "Apr-Jul-clean": spring[valid],
        "Apr-May": q[q.index.month.isin([4, 5])],
        "Jun-Jul": q[q.index.month.isin([6, 7])],
        "Nov-Dec": q[q.index.month.isin([11, 12])],
        "no-Oct2021": q[~((q.index.year == 2021) & (q.index.month == 10))],
        "May16-22": q.loc["2005-05-16":"2005-05-22"],
    }
    scores = []
    contrasts = []
    for label, v in periods.items():
        ss = (v[MODELS].sub(v.obs, axis=0) ** 2).sum()
        for k in MODELS:
            scores.append(
                dict(
                    period=label,
                    model=k,
                    n=len(v),
                    **flow(v[k], v.obs),
                    volume_m3=v[k].sum() * DAY,
                    sse=ss[k],
                )
            )
        for a, b in [
            ("F", "S"),
            ("S", "D"),
            ("S", "U"),
            ("S", "B"),
            ("S", "UB"),
            ("U", "UB"),
            ("B", "UB"),
            ("S", "K1"),
            ("S", "K25"),
            ("F", "UB"),
            ("D", "D25"),
            ("K25", "D25"),
        ]:
            diff = v[b] - v[a]
            day = diff.abs().idxmax()
            z = frames[b].lateral.loc[v.index] - frames[a].lateral.loc[v.index]
            date = z.abs().idxmax()
            contrasts.append(
                {
                    "period": label,
                    "old": a,
                    "new": b,
                    "date": day.date(),
                    "obs_m3_s": v.at[day, "obs"],
                    "old_m3_s": v.at[day, a],
                    "new_m3_s": v.at[day, b],
                    "total_change_m3": diff.sum() * DAY,
                    "sse_delta": ss[b] - ss[a],
                    "lateral_date": date.date(),
                    "old_mm": frames[a].at[date, "lateral"],
                    "new_mm": frames[b].at[date, "lateral"],
                    "lateral_change_mm": z.sum(),
                }
            )
    df = pd.DataFrame(scores)
    print(
        df[df.period.isin(["annual", "Apr-Jul"])][
            ["period", "model", "nse", "kge", "r", "bias_pct", "sse"]
        ]
        .round(5)
        .to_string(index=False)
    )
    df.to_csv(out / "scores.csv", index=False, float_format="%.12g")
    pd.DataFrame(contrasts).to_csv(
        out / "contrasts.csv", index=False, float_format="%.12g"
    )
    annual = []
    for y, v in spring.groupby(spring.index.year):
        days = q.loc[str(y)]
        for k in MODELS:
            z = frames[k].loc[v.index]
            annual.append(
                {
                    "year": y,
                    "model": k,
                    "lag_d": center(v[k]) - center(v.obs),
                    "supply_lag_d": center(z.supply) - center(v.obs),
                    "sse": ((v[k] - v.obs) ** 2).sum(),
                    "annual_sse": ((days[k] - days.obs) ** 2).sum(),
                    "volume_m3": v[k].sum() * DAY,
                    "obs_m3": v.obs.sum() * DAY,
                    "lateral_mm": z.lateral.sum(),
                    "surface_mm": z.surface.sum(),
                    "soil_mar31_mm": frames[k].at[f"{y}-03-31", "soil"],
                }
            )
    years = pd.DataFrame(annual)
    print(years.groupby("model").mean().T.round(3).to_string())
    years.to_csv(out / "years.csv", index=False, float_format="%.12g")
    event = q.loc["2005-05-12":"2005-05-26"]
    print(event.loc["2005-05-19"].to_string())
    event.to_csv(out / "outlet-event.csv", index_label="date", float_format="%.12g")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("control", type=Path)
    ap.add_argument("out", type=Path)
    args = ap.parse_args()
    analyze(args.work, args.control, args.out)
