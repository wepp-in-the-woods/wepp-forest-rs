"""Apply the approved R13 review screens to full Blackwood histories, without fitting."""

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from observations import blocks, gauge, prepare, ref, scores, sediment, snow, surveys, x

# Keep the native label distinct from R13 F (archived erosion on new profiles).
arms = ["A", "F", "C"]
models = ["native", *arms]
area = scores.AREA
out = x / "assessment"
checks = []


def write(name, table):
    df = pd.DataFrame(table)
    df.to_csv(out / (name + ".csv"), index=False, float_format="%.12g")
    return df


def test(case, group, target, metric, unit, a, b, obs, limit):
    # No gauge target for internal redistribution. Use the absolute paired change.
    change = abs(b - a) if obs is None else abs(b - obs) - abs(a - obs)
    assert np.isfinite([a, b, change, limit]).all()
    checks.append(
        {
            "case": case,
            "group": group,
            "target": target,
            "metric": metric,
            "unit": unit,
            "reference": a,
            "candidate": b,
            "observed": obs,
            "change": change,
            "limit": limit,
            "flag": change > limit,
        }
    )


def runoff(q):
    skill = []
    for name, g in scores.periods(q):
        for k in models:
            skill.append(
                dict(model=k, mask=name, days=len(g), **scores.skill(g[k], g.obs))
            )
    for yr in (1980, 1982):
        g = q.loc[str(yr) :].resample("MS").mean()
        for k in models:
            skill.append(
                dict(
                    model=k,
                    mask=f"monthly {yr}",
                    days=len(g),
                    **scores.skill(g[k], g.obs),
                )
            )
    write("fit", skill)
    months = ["annual", "Nov–Mar", "Apr–Jul", "Aug–Oct"]
    seasonal = []
    cycles = []
    for k in ["obs", *models]:
        for period in months:
            y = q.loc[q.index.month.isin(scores.SEASONS[period]), k]
            seasonal.append(
                {
                    "model": k,
                    "period": period,
                    "mm": y.sum() * scores.MM / 46,
                    "p10": y.quantile(0.1),
                }
            )
        for year, g in q[k].groupby(q.index.year):
            spring = g[g.index.month.isin(scores.SEASONS["Apr–Jul"])]
            center, half = scores.ref.timing(spring)
            cycles.append(
                {
                    "model": k,
                    "year": year,
                    "mm": g.sum() * scores.MM,
                    "centroid": center,
                    "half": half,
                }
            )
    season = write("season", seasonal).set_index(["model", "period"])
    timing = write("annual", cycles)
    for k in arms[1:]:
        for p in months:
            r = [season.loc[m, p] for m in ["A", k, "obs"]]
            test(k, "water", p, "volume", "mm", *[v.mm for v in r], 10)
            if p == "Aug–Oct":
                test(k, "water", p, "low p10", "m³/s", *[v.p10 for v in r], 0.02)
        for key in ["centroid", "half"]:
            y = timing.pivot(index="year", columns="model", values=key)
            for group, limit in [("water", 3), ("D7a timing", 2)]:
                test(
                    k,
                    group,
                    "Apr–Jul",
                    key + " MAE",
                    "day",
                    *(abs(y[m] - y.obs).mean() for m in ["A", k]),
                    0,
                    limit,
                )


def floods(q, paths):
    pools = []
    events = []
    for k in models:
        data = scores.ref.peaks(
            q[[k, "obs"]].rename(columns={k: "sim"}), "blackwood", "full"
        )
        for pool, sub in data.groupby("pool"):
            assert len(sub) == 50
            for size in [20, 50]:
                p = sub[sub["rank"] <= size]
                pairs = [
                    q.loc[
                        t - pd.Timedelta(days=3) : t + pd.Timedelta(days=3), ["obs", k]
                    ]
                    for t in pd.to_datetime(p.date)
                ]
                pools.append(
                    dict(
                        model=k,
                        pool=pool,
                        n=size,
                        mae=np.mean([abs(v[k] - v.obs).mean() for v in pairs]),
                        duration=np.mean(
                            [(v[k] >= v.obs.iloc[3] / 2).sum() for v in pairs]
                        ),
                        observed_duration=np.mean(
                            [(v.obs >= v.obs.iloc[3] / 2).sum() for v in pairs]
                        ),
                        **scores.ref.reduction(p),
                    )
                )
        events.append(data.assign(model=k))
    write("pools", pools)
    events = write("events", pd.concat(events))
    all_events = events.query("pool=='all'").set_index(["model", "date"])
    for k in arms[1:]:
        for t, b in all_events.loc[k].iterrows():
            a = all_events.loc["A", t]
            for key, target in [
                ("same", "obs"),
                ("best", "obs"),
                ("sim7", "obs7"),
                ("sim3", "obs3"),
            ]:
                unit = "m³/s" if target == "obs" else "m³"
                test(
                    k,
                    "flood",
                    t,
                    key,
                    unit,
                    a[key],
                    b[key],
                    b[target],
                    0.05 * b[target],
                )
            test(k, "flood", t, "lag", "day", a.lag, b.lag, 0, 1)
    series = []
    for k in arms:
        h = blocks(paths[k], q[k])
        series.append(h.assign(model=k))
    all_blocks = write("blocks", pd.concat(series))
    storms = []
    for (k, t), g in all_blocks.groupby(["model", "event"]):
        storms.append(
            {
                "model": k,
                "event": t,
                "obs": g.observed.max(),
                "peak": g.sim.max(),
                "lag_h": (
                    np.argmax(g.sim.to_numpy()) - np.argmax(g.observed.to_numpy())
                )
                * 0.5,
                "volume_m3": g.sim.sum() * 1800,
                "observed_m3": g.observed.sum() * 1800,
            }
        )
    sub = write("storms", storms).set_index(["model", "event"])
    for k in arms[1:]:
        for t, b in sub.loc[k].iterrows():
            a = sub.loc["A", t]
            test(k, "half-hour", t, "peak", "m³/s", a.peak, b.peak, b.obs, b.obs * 0.05)
            test(k, "half-hour", t, "lag", "h", a.lag_h, b.lag_h, 0, 3)


def snow_checks():
    # F and C share water. Use C for depth after the exact WAT and transfer checks.
    paths = {k: x / k for k in ["A", "C"]}
    grids = write("grids", surveys(paths))
    years = prepare(paths)
    stations = snow.stations(years)
    for record in stations:
        mask = (
            (years.site == record["site"])
            & (years.hill == record["hill"])
            & (years.model == record["model"])
        )
        record["peak_day_mae"] = years.loc[mask, "peak_lag"].abs().mean()
    stations = write("stations", stations).set_index(["model", "site", "hill"])
    write("station_years", years)
    for k in arms[1:]:
        for row in grids.query(
            "source=='ASO' and group=='all' and close==end"
        ).itertuples():
            test(k, "ASO", row.end, "SWE", "mm", row.A, row.C, row.grid_mm, 10)
            test(
                k,
                "ASO",
                row.end,
                "depth",
                "m",
                row.A_depth_m,
                row.C_depth_m,
                row.grid_depth_m,
                0.05,
            )
        for (site, hill), b in stations.loc["C"].iterrows():
            a = stations.loc["A", site, hill]
            for metric, limit, unit in [
                ("peak_mae", 10, "mm"),
                ("melt_mae", 3, "day"),
                ("peak_day_mae", 3, "day"),
            ]:
                test(
                    k,
                    "SNOTEL",
                    f"{site} / {hill}",
                    metric,
                    unit,
                    a[metric],
                    b[metric],
                    0,
                    limit,
                )


def loads(routes):
    obs = sediment().rename(columns={"F": "native"})
    for k in arms:
        obs[k] = routes[k].outlet_kg.loc[obs.index]
    assert obs.notna().all().all()
    write("loads", obs.reset_index())
    rows = []
    for name, g in [
        ("all", obs),
        ("outside", obs[obs.event == 0]),
        ("storms", obs[obs.event > 0]),
        *list(obs[obs.event > 0].groupby("event")),
    ]:
        mass = g[["observed", *models]].sum() / 1000
        rows.append(
            dict(
                window=name,
                first=g.index[0].date(),
                last=g.index[-1].date(),
                days=len(g),
                **mass.to_dict(),
            )
        )
        for k in arms[1:]:
            test(
                k,
                "sediment",
                name,
                "load",
                "t",
                mass.A,
                mass[k],
                mass.observed,
                0.1 * mass.observed,
            )
    write("windows", rows)
    frequency = []
    for prob in [0.90, 0.95, 0.99, 0.995]:
        threshold = obs.observed.quantile(prob)
        for k in ["observed", *models]:
            load = obs[k]
            above = load > threshold
            episodes = above.ne(above.shift()).cumsum()
            grouped = load[above].groupby(episodes[above]).sum()
            frequency.append(
                {
                    "model": k,
                    "probability": prob,
                    "threshold_t": threshold / 1000,
                    "days": above.sum(),
                    "episodes": len(grouped),
                    "mean_days": above.sum() / len(grouped) if len(grouped) else 0,
                    "episode_max_t": grouped.max() / 1000 if len(grouped) else 0,
                    "daily_quantile_t": load.quantile(prob) / 1000,
                    "largest_day_t": load.max() / 1000,
                    "total_t": load.sum() / 1000,
                    "top10_t": load.nlargest(10).sum() / 1000,
                }
            )
    write("frequency", frequency)


def main():
    out.mkdir(exist_ok=True)
    paths = {
        "A": ref / "f100/output",
        **{k: x / "network" / k / "main/output" for k in arms[1:]},
    }
    routes = {
        k: pd.read_csv(x / f"{k}.daily.csv", index_col="date", parse_dates=True)
        for k in arms
    }
    hills = {k: pd.read_parquet(x / f"{k}.hills.parquet") for k in arms}
    q = gauge().rename(columns={"F": "native"})
    for k in arms:
        assert q.index.equals(routes[k].index) and q.index.equals(hills[k].index)
        q[k] = routes[k].q
    for k in [
        "gauge_m3",
        "gauge_peak_m3_s",
        "hill_recharge_m3",
        "spring_m3",
        "spill_admitted_m3",
        "closing_shallow_m3",
        "channel_recharge_m3",
    ]:
        np.testing.assert_array_equal(routes["F"][k], routes["C"][k])
    for k in [
        "surface_m3",
        "lateral_m3",
        "bottom_drainage_m3",
        "et",
        "SoilWaterTotal",
        "Snow-Water",
    ]:
        np.testing.assert_array_equal(hills["F"][k], hills["C"][k])
    for name, cols in [
        ("gauge_interval", ["gauge_m3", "routed_m3"]),
        ("reach_groundwater", None),
    ]:
        t = [
            pq.read_table(paths[k] / f"interchange/{name}.parquet", columns=cols)
            for k in arms[1:]
        ]
        assert t[0].equals(t[1]), name
    write("outlet", q.reset_index())
    runoff(q)
    floods(q, paths)
    loads(routes)
    water(hills, routes)
    snow_checks()
    tab = write("screens", checks)
    print(tab.groupby(["case", "group"]).flag.agg(["sum", "count"]))


def water(hills, routes):
    volume = [
        "surface_m3",
        "lateral_m3",
        "bottom_drainage_m3",
        "hill_recharge_m3",
        "channel_recharge_m3",
        "spring_m3",
        "spill_admitted_m3",
        "channel_intake_m3",
        "channel_soil_return_m3",
        "gauge_m3",
        "deep_seepage_m3",
    ]
    loads = [
        "hills_kg",
        "detached_kg",
        "deposited_kg",
        "released_kg",
        "outlet_kg",
        "bed_change_kg",
        "susp_change_kg",
    ]
    stocks = [
        "SoilWaterTotal",
        "Snow-Water",
        "frozwt",
        "ProfilePorosityCap",
        "ProfileFCStore",
        "ProfileWPStore",
        "depth_m",
        "closing_shallow_mm",
    ]
    sums = [
        "P",
        "RM",
        "et",
        "Ep",
        "Es",
        "Er",
        "snow_mm",
        "pack_rain_mm",
        "pack_release_mm",
    ]
    series = {}
    rows = []
    hydro = []
    contrasts = []
    for k, h in hills.items():
        r = routes[k]
        v = h.copy()
        if k == "F":
            for field in ("depth_m", "snow_mm", "pack_rain_mm", "pack_release_mm"):
                v[field] = hills["C"][field]
        v["closing_shallow_mm"] = r.closing_shallow_m3 * 1000 / area
        for field in volume:
            v[field[:-3] + "_mm"] = (h if field in h else r)[field] * 1000 / area
        for field in loads:
            v[field[:-3] + "_t"] = r[field] / 1000
        fluxes = (
            sums + [a[:-3] + "_mm" for a in volume] + [a[:-3] + "_t" for a in loads]
        )
        series[k] = v[fluxes + stocks]
        v["q"] = r.q
        v["peak"] = r.peak
        hydro.append(
            v.loc["1996-12-29":"1997-01-04", fluxes + stocks + ["q", "peak"]]
            .rename_axis("date")
            .reset_index()
            .assign(model=k)
        )
        for period, m in list(scores.SEASONS.items())[:4] + [("Sep", [9])]:
            g = v.loc[v.index.month.isin(m)]
            rows.append(
                dict(
                    model=k,
                    period=period,
                    **(g[fluxes].sum() / 46).to_dict(),
                    **g[stocks].mean().to_dict(),
                )
            )
    totals = write("budget", rows).set_index(["model", "period"])
    write("january", pd.concat(hydro))
    for k in arms[1:]:
        for p in ["Nov–Mar", "Apr–Jul", "Aug–Oct", "Sep"]:
            for field in ["SoilWaterTotal"] if p == "Sep" else ["RM", "et"]:
                test(
                    k,
                    "process",
                    p,
                    field,
                    "mm",
                    totals.loc[("A", p), field],
                    totals.loc[(k, p), field],
                    None,
                    15,
                )
    for k, base in [("C", "A"), ("F", "A"), ("C", "F")]:
        for field in fluxes + stocks:
            a, b = series[base][field], series[k][field]
            change = b - a
            assert np.isfinite(change).all()
            day = change.abs().idxmax()
            contrasts.append(
                {
                    "case": k,
                    "base": base,
                    "field": field,
                    "date": day.date(),
                    "old": a.loc[day],
                    "new": b.loc[day],
                    "difference": change.loc[day],
                    "aggregation": "mean" if field in stocks else "sum",
                    "whole_change": change.mean() if field in stocks else change.sum(),
                }
            )
    write("differences", contrasts)
    # Retain separate daily supply and outlet series for inspecting individual events.
    daily = pd.concat([g.assign(model=k) for k, g in series.items()])
    daily.rename_axis("date").reset_index().to_csv(
        out / "water.csv.gz",
        index=False,
        float_format="%.12g",
        compression={"method": "gzip", "mtime": 0},
    )


if __name__ == "__main__":
    assert __debug__
    main()
