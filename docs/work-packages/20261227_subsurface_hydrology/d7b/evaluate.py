"""Paired gauge and hillslope consequences on the frozen D7a / N5 masks."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from reduce import HERE, RATE
from scores import N5, blocks, ref, skill

D7 = HERE.parent / "d7a"
D71 = HERE.parent / "d7a1"
SEASONS = {
    "Annual": range(1, 13),
    "Nov–Mar": [11, 12, 1, 2, 3],
    "Apr–Jul": [4, 5, 6, 7],
    "Aug–Oct": [8, 9, 10],
}
FLUX = [
    "precip",
    "liquid",
    "et",
    "surface",
    "lateral",
    "deep",
    "base",
    "delivery",
    "exchange",
]
STOCK = ["soil", "swe", "gw"]


def write(path, data):
    pd.DataFrame(data).to_csv(path, index=False, float_format="%.12g")


def gauge(basin):
    path = D7 / "daily.csv" if basin == "blackwood" else N5 / "cedar.csv"
    df = pd.read_csv(path, index_col="date", parse_dates=True)
    return df[["obs", "estimated"]].copy()


def masks(basin):
    if basin == "blackwood":
        return {
            "1980–2025": ("1980", "2025"),
            "1982–2025": ("1982", "2025"),
            "1989–2005": ("1989", "2005"),
        }
    return {"1982–1994": ("1982", "1994"), "1995–2003": ("1995", "2003-09-29")}


def bootstrap(q, models):
    years = q.index.year.nunique()
    w = np.random.default_rng(20261226).multinomial(
        years, np.full(years, 1 / years), size=10000
    )
    samples = {}
    for key in models:
        b = ref.bootstrap(q[[key, "obs"]].rename(columns={key: "sim"}), w)
        b["joint"] = (b["nse"] + b["kge"]) / 2
        samples[key] = b
    for k in models[:-1]:
        out = {"control": k}
        diff = q[models[-1]] - q[k]
        day = diff.abs().idxmax()
        out.update(
            largest=day.date(), delta_m3s=diff.at[day], total_Mm3=diff.sum() * 0.0864
        )
        for col in samples[k]:
            lo, hi = np.quantile(
                samples[models[-1]][col] - samples[k][col], [0.025, 0.975]
            )
            out.update({col + "_lo": lo, col + "_hi": hi})
        yield out


def summaries(basin, q, land, mm, add):
    for period, (start, end) in masks(basin).items():
        sel = q.loc[start:end]
        assert sel.notna().all().all()
        if basin == "cedar":
            label = "fit" if start == "1982" else "validation"
            mask = ref.masks[(ref.masks.basin == "cedar") & (ref.masks.period == label)]
            for row in mask.itertuples():
                a = sel if row.selection == "all" else sel[sel.estimated == 0]
                assert a.index.equals(ref.dates(row))
        for r in bootstrap(sel, list(land)):
            add("uncertainty", period=period, **r)
        # Keep partial 2003 in skill scores. Use only complete years for flux and timing.
        full = sel.loc[:"2002"] if end == "2003-09-29" else sel
        years = full.index.year.nunique()
        # D7a1 uses the same seven dry dates and measured starting day
        # for all treatments. Keep the opening eligibility explicit.
        dry = (
            sel.index.month.isin([8, 9])
            & (sel.index.day > 7)
            & (sel.estimated.rolling(8).sum() == 0)
            & (next(iter(land.values())).loc[sel.index, "liquid"].rolling(7).max() == 0)
        )
        for key in ["obs", *land]:
            start_q = sel[key].shift(7)
            retained = sel.loc[dry & (start_q > 0), key] / start_q[dry & (start_q > 0)]
            add(
                "dry",
                period=period,
                model=key,
                windows=int(dry.sum()),
                end_m3s=sel.loc[dry, key].median(),
                positive_starts=len(retained),
                retained_pct=100 * retained.median(),
            )
            if key != "obs":
                for mask, dates in [
                    ("all", sel),
                    ("measured", sel[sel.estimated == 0]),
                ]:
                    daily = dates[[key, "obs"]]
                    for step, d in [
                        ("daily", daily),
                        ("monthly", daily.resample("MS").mean().dropna()),
                    ]:
                        add(
                            "fit",
                            period=period,
                            model=key,
                            mask=mask,
                            step=step,
                            n=len(d),
                            estimated=int(dates.estimated.sum()),
                            **skill(d[key], d.obs),
                        )
            timing = []
            for yr, y in full.groupby(full.index.year):
                spring = y.loc[y.index.month.isin(SEASONS["Apr–Jul"])]
                lag = np.array(ref.timing(spring[key])) - np.array(
                    ref.timing(spring.obs)
                )
                timing.append(lag)
            cen, half = np.abs(timing).mean(axis=0)
            for season, months in SEASONS.items():
                dates = full.index[full.index.month.isin(months)]
                z = full.loc[dates, key]
                r = {
                    "period": period,
                    "model": key,
                    "years": years,
                    "season": season,
                    "outlet": z.sum() * mm / years,
                    "p10": z.quantile(0.10),
                }
                if season == "Apr–Jul":
                    r.update(centroid_mae=cen, half_mae=half)
                if key != "obs":
                    x = land[key].loc[dates]
                    r.update({c: x[c].sum() / years for c in FLUX})
                    r.update({c: x[c].mean() for c in STOCK})
                    r["base_pct"] = 100 * r["base"] / r["delivery"]
                    if season == "Aug–Oct":
                        r["sept"] = x.loc[x.index.month == 9, "soil"].mean()
                add("budget", **r)
            for m in range(1, 13):
                days = full.index[full.index.month == m]
                r = {
                    "period": period,
                    "month": m,
                    "model": key,
                    "q": full.loc[days, key].mean(),
                }
                if key != "obs":
                    x = land[key].loc[days]
                    r.update({c: x[c].sum() / years for c in FLUX})
                    r.update({c: x[c].mean() for c in STOCK})
                add("monthly", **r)
    for model, x in land.items():
        for year, y in x.groupby(x.index.year):
            obs = q.loc[y.index, "obs"]
            add(
                "annual",
                year=year,
                model=model,
                outlet=y.q.sum() * mm,
                observed=obs.sum(min_count=len(y)) * mm,
                **{k: y[k].sum() for k in FLUX},
                base_pct=100 * y.base.sum() / y.delivery.sum(),
                sept=y.loc[y.index.month == 9, "soil"].mean(),
            )


def events(basin, q, land, home, add):
    for period in ["full"] if basin == "blackwood" else ["fit", "validation"]:
        for key in land:
            y = q[["obs", key]].rename(columns={key: "sim"})
            tab = ref.peaks(y, basin, period)
            for r in tab.to_dict("records"):
                add("events", model=key, **r)
    if basin == "blackwood":
        half = blocks(home, "Rule", land["Rule"])
        prior = pd.read_csv(D71 / "half.csv", parse_dates=["start"])
        assert half.start.equals(prior.start)
        np.testing.assert_allclose(half.observed, prior.observed)
        for k in ["D25", "Survey"]:
            half[k] = prior[k]
        for r in half.to_dict("records"):
            add("half", **r)
        for event, v in half.groupby("event"):
            for k in land:
                add(
                    "storms",
                    model=k,
                    event=event,
                    peak=v[k].max(),
                    obs=v.observed.max(),
                    lag_h=0.5 * (np.argmax(v[k]) - np.argmax(v.observed)),
                    obs_m3=v.observed.sum() * 1800,
                    model_m3=v[k].sum() * 1800,
                )


def screens(tables, models, add):
    def compare(control, metric, target, unit, bound, x, y, o=None):
        change = abs(x - y) if o is None else abs(x - o) - abs(y - o)
        add(
            "screens",
            control=control,
            metric=metric,
            target=target,
            unit=unit,
            observed=o,
            control_value=y,
            rule_value=x,
            change=change,
            limit=bound,
            flag=change > bound,
        )

    v = pd.DataFrame(tables["budget"]).set_index(["model", "period", "season"])
    flood = pd.DataFrame(tables["events"])
    flood = flood[~flood.pool.isin(["Apr-Jul", "Nov-Dec"])].set_index(["model", "date"])
    for control in models[:-1]:
        for period, season in v.loc["obs"].index:
            if control in ("D25", "Survey") and period != "1980–2025":
                continue
            x, y, o = [v.loc[(m, period, season)] for m in ("Rule", control, "obs")]
            tag = period + " " + season
            compare(
                control,
                "Outlet",
                tag,
                "mm",
                25 if season == "Annual" else 15,
                x.outlet,
                y.outlet,
                o.outlet,
            )
            if season == "Aug–Oct":
                compare(control, "P10", tag, "m³/s", 0.02, x.p10, y.p10, o.p10)
                compare(control, "September soil", tag, "mm", 15, x.sept, y.sept)
            if season == "Apr–Jul":
                for k in ("centroid_mae", "half_mae"):
                    compare(control, k, tag, "days", 2, x[k], y[k], 0)
            if season != "Annual":
                for k in ["et", "liquid"]:
                    compare(control, k, tag, "mm", 15, x[k], y[k])
        for date, x in flood.loc["Rule"].iterrows():
            y = flood.loc[control, date]
            compare(control, "Peak", date, "m³/s", x.obs / 10, x.best, y.best, x.obs)
            compare(control, "Lag", date, "days", 1, x.lag, y.lag, 0)
            for label, m, o in [
                ("Week", "sim7", "obs7"),
                ("Recession", "sim3", "obs3"),
            ]:
                compare(
                    control,
                    label,
                    date,
                    "Mm³",
                    x[o] / 1e7,
                    x[m] / 1e6,
                    y[m] / 1e6,
                    x[o] / 1e6,
                )
        if "storms" in tables:
            z = pd.DataFrame(tables["storms"]).set_index(["model", "event"])
            for t, x in z.loc["Rule"].iterrows():
                y = z.loc[control, t]
                compare(
                    control, "30 min peak", t, "m³/s", x.obs / 10, x.peak, y.peak, x.obs
                )
                compare(control, "30 min lag", t, "h", 3, x.lag_h, y.lag_h, 0)
                compare(
                    control,
                    "48 h",
                    t,
                    "Mm³",
                    x.obs_m3 / 1e7,
                    x.model_m3 / 1e6,
                    y.model_m3 / 1e6,
                    x.obs_m3 / 1e6,
                )


def extract(root, prior, basin):
    black = basin == "blackwood"
    labels = (
        {"D25": "D25", "Rule": "blackwood"}
        if black
        else {"Map": "map", "Rule": "fallback"}
    )
    data = {}

    def add(table, **fields):
        data.setdefault(table, []).append(fields)

    land = {}
    audits = {}
    for key, label in labels.items():
        folder = root / "checks" / label
        x = pd.read_parquet(folder / "all.parquet")
        meta = json.loads((folder / "summary.json").read_text())
        add("closure", model=key, **meta)
        audits[key] = pd.read_csv(folder / "audit.csv").set_index("hill")
        land[key] = x
    if black:
        from analysis import route_data

        survey = pd.read_parquet(prior / "survey_land.parquet").join(
            route_data(prior / "ksource-b0.04")
        )
        survey["delivery"] = survey.surface + survey.lateral + survey.base
        survey["gw"] = survey.base * (1 / RATE[basin] - 1)
        land = {"D25": land["D25"], "Survey": survey, "Rule": land["Rule"]}
        original = pd.read_csv(D71 / "daily.csv", index_col="date", parse_dates=True)
        for key in ("D25", "Survey"):
            np.testing.assert_allclose(land[key].q, original[key], rtol=1e-8)
    else:
        m = pd.read_csv(root / "map/manifest.csv")
        pd.testing.assert_frame_equal(m, pd.read_csv(root / "fallback/manifest.csv"))
        inputs = (
            m.groupby(["key", "depth_mm", "chkey", "sha256"])
            .size()
            .reset_index(name="ofes")
        )
        pd.testing.assert_frame_equal(inputs, pd.read_csv(HERE / "sources.csv"))
    control = next(iter(land))
    area = meta["area"]
    q = gauge(basin).reindex(land["Rule"].index)
    daily = q.copy()
    for k, x in land.items():
        assert x.index.equals(q.index)
        q[k] = daily[k] = x.q
        for col in [
            "surface",
            "lateral",
            "base",
            "deep",
            "soil",
            "swe",
            "et",
            "liquid",
            "precip",
        ]:
            daily[k + "_" + col] = x[col]
        for col in ["precip", "liquid", "swe", "q"]:
            delta = x[col] - land[control][col]
            peak = delta.abs().idxmax()
            add(
                "differences",
                model=k,
                field=col,
                date=peak.date(),
                delta=delta[peak],
                control=land[control].at[peak, col],
                candidate=x.at[peak, col],
                total=delta.sum(),
            )
    if black:
        daily["wepp_260430"] = original.F
    a, b = audits[control], audits["Rule"]
    np.testing.assert_array_equal(a[["area", "old", "new"]], b[["area", "old", "new"]])
    assert (a.k == a.old).all() and (b.k == b.new).all()
    if black:
        history = pd.read_csv(root / "blackwood/manifest.csv").set_index("hill").history
    else:
        history = pd.Series("fresh", index=a.index)
    for i in a.index:
        row = a.loc[i]
        r = {
            "hill": i,
            "area": row.area,
            "ofes": int(row.ofes),
            "old": row.old,
            "new": row.new,
            "history": history.at[i],
            "rule_pass": b.at[i, "pass_sha256"],
            "control_pass": a.at[i, "pass_sha256"],
        }
        for c in [
            "surface",
            "lateral",
            "deep",
            "et",
            "base",
            "sept",
            "liquid",
            "precip",
        ]:
            r[c] = a.at[i, c]
            r[c + "_rule"] = b.at[i, c]
        add("hills", **r)
    summaries(basin, q, land, 86400000 / area, add)
    events(basin, q, land, root / "blackwood", add)
    screens(data, list(land), add)
    out = HERE / basin
    out.mkdir(exist_ok=True)
    for name, rows in data.items():
        write(out / (name + ".csv"), rows)
    write(out / "daily.csv", daily.rename_axis("date").reset_index())


if __name__ == "__main__":
    prior, root = [Path(p).resolve() for p in sys.argv[1:3]]
    for name in sys.argv[3:]:
        extract(root, prior, name)
