"""Score connected Blackwood runs on the S12 outlet and S13 snow samples."""

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from hills import HERE, MODES, S12, SITES, sha

# isort: split
# Load the S12 and S13 analysis paths set up by hills.
from audit import trial_outlet
from outlet.basin import EVENTS, M3_PER_MM, account, window
from score import flow, observations, sediment

REF = S12 / "calibrated"
MODELS = ["D", "HD", "S", "HS", "F"]
SEASONS = {
    "Nov-Dec": (11, 12),
    "Jan-Mar": (1, 3),
    "Apr-May": (4, 5),
    "Jun-Jul": (6, 7),
    "Apr-Jul": (4, 7),
    "annual": (1, 12),
}


def read(path):
    return pd.read_csv(path, index_col="date", parse_dates=True)


def write(dest, name, rows):
    pd.DataFrame(rows).to_csv(dest / f"{name}.csv", index=False, float_format="%.12g")


def conditioned_days(x, site, hill):
    """Hold the published S13 November–December dates fixed, then match candidate state."""
    nd = read(S12 / "drainage/flows.csv").obs20
    z = x.loc[nd.index[~nd]]
    z = z[z.kind != "other"]
    for kind, t in z.groupby("kind"):
        matched = (t.HD_open.gt(0) == t.D_open.gt(0)) & (t.HD_p.gt(0) == t.D_p.gt(0))
        for label, sample in [
            ("S13", t),
            ("common", t[matched]),
            ("common_V", t[matched & t.strict]),
        ]:
            for m in MODELS:
                diff = sample[m + "_change"] - sample.obs_change
                yield {
                    "site": site,
                    "hill": hill,
                    "kind": kind,
                    "sample": label,
                    "model": m,
                    "days": len(sample),
                    "obs_p": sample.obs_p.sum(),
                    "p": sample[m + "_p"].sum(),
                    "obs_change": sample.obs_change.sum(),
                    "change": sample[m + "_change"].sum(),
                    "liquid": sample[m + "_rm"].sum(),
                    "change_mae": diff.abs().mean(),
                    "gain_gt_p": sample.gain_gt_p.sum(),
                }


def timing(work, archive, dest):
    """Largest paired precipitation displacement, first affected hillslope."""
    import pyarrow.parquet as pq

    days = pd.date_range("1986-03-06", "1986-03-09")
    cli = archive / "P25/full/distributed/runs/p1.cli"
    met = pd.read_csv(cli, sep=r"\s+", skiprows=15, header=None)
    met.index = pd.to_datetime({"year": met[2], "month": met[1], "day": met[0]})
    rows = []
    for m in ["D", "HD", "S", "HS"]:
        run = (work if m.startswith("H") else archive / "P25") / "full" / MODES[m[-1]]
        table = (
            pq.ParquetFile(run / "hills/1/interchange/H.wat.parquet")
            .read(columns=["year", "julian", "OFE", "P", "RM", "Snow-Water"])
            .to_pandas()
        )
        x = table[table.OFE == 1].copy()
        x.index = pd.to_datetime(
            x.year.astype(str) + x.julian.astype(str).str.zfill(3), format="%Y%j"
        )
        x["opening"] = x["Snow-Water"].shift()
        for day in days:
            row = x.loc[day]
            rows.append(
                {
                    "model": m,
                    "hill": 1,
                    "ofe": 1,
                    "date": day.date(),
                    "tmin": met.at[day, 8],
                    "source_mm": met.at[day, 3],
                    "hours": met.at[day, 4],
                    "received": row.P,
                    "opening": row.opening,
                    "closing": row["Snow-Water"],
                    "liquid": row.RM,
                }
            )
        np.testing.assert_allclose(
            x.loc[days[1:3], "P"].sum(), met.loc[days[1:3], 3].sum(), rtol=1e-7
        )
    write(dest, "timing", rows)


def stations(scratch, dest):
    snow = pd.read_csv(scratch / "snow/daily.csv", parse_dates=["date"])
    years = pd.read_csv(HERE.parent / "snow/years.csv").query("lag == 0")
    stats, peaks, conditions = [], [], []
    for (site, hill), rows in snow.groupby(["site", "hill"]):
        x = rows.set_index("date")
        x = x.join(read(scratch / f"forest/hill{hill}.csv"))
        for m in "DS":
            x = x.join(
                read(dest / f"{m}{hill}.csv")[["swe", "depth", "p", "rm"]].add_prefix(
                    "H" + m + "_"
                )
            )
            x["H" + m + "_open"] = x["H" + m + "_swe"].shift()
            x["H" + m + "_change"] = x["H" + m + "_swe"].diff()
        conditions.extend(conditioned_days(x, site, hill))
        sample = years[(years.site == site) & (years.hill == hill)]
        x = x[x.wy.isin(sample.wy)]
        assert x.wy.nunique() == len(sample)
        for m in MODELS:
            pair = {"site": site, "hill": hill, "model": m}
            by_year = x.groupby("wy")
            stock = by_year[m + "_swe"]
            observed = by_year.obs_swe
            assert x[["obs_swe", m + "_swe"]].notna().all().all()
            np.testing.assert_allclose(
                observed.max(), sample.sort_values("wy").obs_peak
            )
            peak = stock.max()
            when = stock.idxmax()
            if m in "DS":
                np.testing.assert_allclose(peak, sample.sort_values("wy")[m + "_peak"])
            for y in peak.index:
                peaks.append(
                    dict(
                        **pair,
                        wy=y,
                        peak=peak[y],
                        date=when[y].date(),
                        obs_peak=observed.max()[y],
                        obs_date=observed.idxmax()[y].date(),
                    )
                )
            dt = (when - observed.idxmax()).dt.days
            row = dict(
                **pair,
                years=len(sample),
                obs_peak=observed.max().mean(),
                peak=peak.mean(),
                peak_mae=(peak - observed.max()).abs().mean(),
                timing_bias_days=dt.mean(),
                timing_mae_days=dt.abs().mean(),
            )
            for var in ["swe"] if m == "F" else ["swe", "depth"]:
                error = (x[m + "_" + var] - x["obs_" + var]).dropna()
                row.update(
                    {
                        var + "_n": len(error),
                        var + "_bias": error.mean(),
                        var + "_mae": error.abs().mean(),
                        var + "_rmse": np.sqrt((error**2).mean()),
                    }
                )
            stats.append(row)
    fixed = (
        pd.DataFrame(conditions)
        .query("model=='D' and sample=='S13'")
        .set_index(["site", "hill", "kind"])
        .sort_index()
    )
    old = (
        pd.read_csv(HERE.parent / "snow/samples.csv")
        .query("period=='ND' and lag==0 and sample=='out_obs20'")
        .set_index(["site", "hill", "kind"])
        .sort_index()
    )
    assert fixed.days.equals(old.days)
    np.testing.assert_allclose(fixed.obs_change, old.obs_change, atol=1e-7)
    write(dest, "conditions", conditions)
    write(dest, "stations", stats)
    write(dest, "peaks", peaks)


def scores(q, dest, models=MODELS):
    seasons, stats, events = [], [], []
    cols = ["obs", *models]
    daily = q[cols]
    assert np.isfinite(daily).all().all()
    periods = {
        "daily": daily,
        "monthly": daily.resample("MS").mean(),
        "no estimates": daily[~q.estimated],
        "no estimates or F flags": daily[~q.estimated & ~q.F_flag],
        "omit Oct 2021": daily[daily.index.strftime("%Y-%m") != "2021-10"],
    }
    for label, (first, last) in SEASONS.items():
        part = daily[daily.index.month.isin(range(first, last + 1))]
        if label != "annual":
            periods[label] = part
        for year, frame in part.groupby(part.index.year):
            for m in cols:
                y = frame[m]
                seasons.append(
                    {
                        "period": label,
                        "year": year,
                        "model": m,
                        "mm": y.sum() * 86400 / M3_PER_MM,
                        "centroid_day": np.average(np.arange(len(y)), weights=y),
                        "half_day": y.cumsum().searchsorted(y.sum() / 2),
                        "sse": ((y - frame.obs) ** 2).sum(),
                    }
                )
    write(dest, "years", seasons)
    means = (
        pd.DataFrame(seasons)
        .groupby(["period", "model"], sort=False)[["mm", "centroid_day", "half_day"]]
        .mean()
        .reset_index()
    )
    write(dest, "means", means)
    for label, t in periods.items():
        for m in models:
            diff = t[m] - t.obs
            i = diff.abs().idxmax()
            stats.append(
                dict(
                    period=label,
                    model=m,
                    n=len(t),
                    **flow(t[m], t.obs),
                    sse=(diff**2).sum(),
                    largest_date=i.date(),
                    error_m3_s=diff[i],
                    obs_at_date=t.obs[i],
                    sim_at_date=t[m][i],
                    volume_m3=t[m].sum() * 86400 if label != "monthly" else None,
                )
            )
    write(dest, "scores", stats)
    centers = pd.read_csv(REF / "events.csv", parse_dates=["date"])
    for m in models:
        e = centers.query("model == 'D'").copy()
        e["model"] = m
        e["same_day_m3_s"] = e.date.map(q[m])
        e["max_day_m3_s"] = e.date.map(q[m].rolling(3, center=True).max())
        e["sim_7d_m3"] = e.date.map(q[m].rolling(7, center=True).sum() * 86400)
        if m in ["D", "S", "F"]:
            np.testing.assert_allclose(
                e.select_dtypes("number"),
                centers[centers.model == m].select_dtypes("number"),
                rtol=1e-9,
            )
        events.append(e)
    records = pd.concat(events)
    write(dest, "events", records)
    floods = []
    for (m, pool), ranked in records.groupby(["model", "pool"]):
        for n in (20, 50):
            top = ranked[ranked["rank"] <= n]
            assert len(top) == n
            floods.append(
                {
                    "model": m,
                    "pool": pool,
                    "n": n,
                    "peak_bias": 100
                    * (top.max_day_m3_s.sum() / top.obs_m3_s.sum() - 1),
                    "same_day_bias": 100
                    * (top.same_day_m3_s.sum() / top.obs_m3_s.sum() - 1),
                    "volume_bias": 100
                    * (top.sim_7d_m3.sum() / top.obs_7d_m3.sum() - 1),
                    "peak_mae": (top.max_day_m3_s - top.obs_m3_s).abs().mean(),
                }
            )
    write(dest, "floods", floods)


def matched_budgets(archive, dest, q, budgets, histories=None):
    """Use the same published hillslope fields in all histories."""
    if histories is None:
        histories = {
            m: (dest if m.startswith("H") else archive) / f"{m[-1]}.csv"
            for m in MODELS
        }
    rows = []
    for m, path in histories.items():
        series = read(path)
        series["open_swe"] = series.swe.shift()
        series["open_soil"] = series.soil.shift()
        series["outlet"] = q[m] * 86400 / M3_PER_MM
        series["gauge"] = q.obs * 86400 / M3_PER_MM
        series["net_route"] = series.outlet - series.delivery
        series["d_soil"] = series.soil - series.open_soil
        series["d_swe"] = series.swe - series.open_swe
        series["snow_rem"] = series.precip - series.liquid - series.d_swe
        series["unassigned"] = (
            series.liquid
            - series.d_soil
            - series.et
            - series.deep
            - series.surface
            - series.lateral
        )
        cols = [
            "precip",
            "liquid",
            "d_swe",
            "snow_rem",
            "d_soil",
            "et",
            "deep",
            "surface",
            "lateral",
            "unassigned",
            "base",
            "net_route",
            "outlet",
            "gauge",
        ]

        def summarize(t, cols=cols):
            return dict(
                open_swe=t.open_swe.iloc[0],
                closing_swe=t.swe.iloc[-1],
                open_soil=t.open_soil.iloc[0],
                **t[cols].sum(),
            )

        for record in budgets:
            if record["model"] != "HD":
                continue
            start, end = record["start"], record["end"]
            part = series.loc[str(start) : str(end)]
            rows.append(
                dict(
                    model=m, period="interval", start=start, end=end, **summarize(part)
                )
            )
        x = series.loc[q.index]
        for label, (a, b) in SEASONS.items():
            t = x[x.index.month.isin(range(a, b + 1))]
            yearly = pd.DataFrame(
                [summarize(frame) for _, frame in t.groupby(t.index.year)]
            )
            assert len(yearly) == 44
            rows.append(dict(model=m, period=label, **yearly.mean()))
    write(dest, "water", rows)


def main(work, archive, scratch):
    dest = work / "analysis"
    q = read(REF / "daily.csv")
    gauge, loads, evt, windows = observations()
    np.testing.assert_allclose(q.obs, gauge.loc[q.index, "mean_m3_s"])
    runs, sed, budgets, audit = [], [], [], []
    for mode in "DS":
        name = MODES[mode]
        result = trial_outlet(work, name)
        assert result["min_volume_minus_peak_halfstep_m3"] >= 0
        runs.append(result)
        raw = read(work / f"full/{name}.csv")
        m = "H" + mode
        q[m] = raw.volume_m3 / 86400
        summary, _ = sediment(raw.loc[loads.index, "export_kg"], loads, evt, windows)
        sed.append(dict(model=m, **summary))
        h = read(dest / f"{mode}.csv")
        control = read(archive / f"{mode}.csv")
        x = account(work / "full" / name, h, q, m)
        for k in [
            "snow_rem",
            "hill_rem",
            "gw_rem",
            "pass_delta",
            "base_gap",
            "c_snow_rem",
            "c_rem",
            "routing_m3",
            "reported_routing_m3",
            "unmet",
            "error",
        ]:
            i = x[k].abs().idxmax()
            audit.append(
                {
                    "model": m,
                    "quantity": k,
                    "date": i.date(),
                    "signed_at_date": x[k][i],
                    "full_sum": x[k].sum(),
                }
            )
        for k in ["precip", "liquid", "swe", "soil", "delivery", "outlet"]:
            trial, base = (
                (q[m], q[mode])
                if k == "outlet"
                else (h.loc[q.index, k], control.loc[q.index, k])
            )
            diff = trial - base
            i = diff.abs().idxmax()
            audit.append(
                {
                    "model": m,
                    "quantity": k + "_minus_control",
                    "date": i.date(),
                    "signed_at_date": diff[i],
                    "full_sum": diff.sum() if k not in ["swe", "soil"] else None,
                    "trial": trial[i],
                    "control": base[i],
                }
            )
        intervals = [
            x.loc[t:].iloc[:n]
            for t, n in EVENTS + [("2018-04-06", 3), ("1996-12-30", 2)]
        ]
        for start, end in [
            ("2021-10-01", "2022-03-11"),
            ("2022-03-12", "2022-04-09"),
            ("2022-04-10", "2022-05-14"),
            ("2022-04-01", "2022-07-31"),
            ("2021-10-01", "2022-04-09"),
        ]:
            intervals.append(x.loc[start:end])
        for part in [*intervals, x]:
            budgets.append(dict(model=m, **window(part)))
    write(dest, "runs", runs)
    write(dest, "audit", audit)
    write(dest, "budgets", budgets)
    write(
        dest,
        "sediment",
        pd.concat([pd.read_csv(REF / "sediment.csv"), pd.DataFrame(sed)]),
    )
    write(dest, "daily", q[["HD", "HS"]].reset_index())
    matched_budgets(archive, dest, q, budgets)
    scores(q, dest)
    stations(scratch, dest)
    timing(work, archive, dest)
    with (dest / "stations.sha256").open("w") as f:
        for m in "DS":
            for hill in sorted(SITES):
                name = f"{m}{hill}.csv"
                print(sha(dest / name), name, sep="  ", file=f)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ["work", "archive", "scratch"]:
        p.add_argument(arg, type=Path)
    args = p.parse_args()
    main(args.work, args.archive, args.scratch)
