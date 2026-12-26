"""Fixed observation support, with separate diagnostics for ice availability."""

import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from simulate import REFS, TRIALS, C, F, save

# isort: split
from compare import complete, stats, windows
from replay import SOURCES, check, table
from study import profile, state


def probes(source, x):
    name = "774221.tab"
    check(source / name, SOURCES[name][1])
    disks = table(source / name).reindex(x.index)
    h = disks.iloc[:, 1:12].to_numpy()
    t = disks.iloc[:, 12:23].to_numpy()
    p = profile(x, h, t)
    assert state(p).equals(x.profile)
    values = pd.DataFrame(
        np.where(
            (h > 0.01) & (np.round(x.depth.to_numpy()[:, None] - h, 6) > 0.1), t, np.nan
        ),
        index=x.index,
    )
    return values.mean(axis=1).where(p.span & x.profile.ne("missing"))


def cohorts(x):
    ok = complete(x)
    yield "snow", ok
    yield "winter", ok & x.index.month.isin([12, 1, 2])
    yield "spring", ok & x.index.month.isin([3, 4, 5])
    yield "rain", ok & x.rain.gt(0)
    yield "dry", ok & x.dry
    yield "dry_cold", ok & x.dry & x.profile.eq("cold")
    yield "dry_near", ok & x.dry & x.profile.eq("near")
    yield "cold_rain", ok & x.rain.gt(0) & x.profile.eq("cold")


def temperatures(x, y, key, all_ice, tabs):
    dry = x.depth.gt(0) & x.dry
    for when, sample in [("night", dry & x.sw.eq(0)), ("day", dry & x.sw.gt(20))]:
        for target, valid in [("skin", x.skin_ok), ("probes", x.probes.notna())]:
            eligible = sample & valid
            for common, ice in [("paired", all_ice), ("own", y.swe.gt(0))]:
                mask = eligible & ice
                obs = x.loc[mask, target]
                model = y.temp[mask]
                tabs["temperature"].append(
                    dict(
                        case=key,
                        period=when,
                        reference=target,
                        sample=common,
                        eligible=eligible.sum(),
                        **stats(model, obs),
                    )
                )


def survey(x, y, key, tabs):
    for yr, g in x.groupby("season"):
        for start, end in itertools.pairwise(g.manual.dropna().index):
            a = y.loc[start:end].iloc[1:]
            b = g.loc[start:end].iloc[1:]
            delta = g.manual[end] - g.manual[start]
            change = y.swe[end] - y.swe[start]
            tabs["pits"].append(
                {
                    "case": key,
                    "season": yr,
                    "start": start,
                    "end": end,
                    "pit_open": g.manual[start],
                    "pit_close": g.manual[end],
                    "sim_open": y.swe[start],
                    "sim_close": y.swe[end],
                    "observed_change": delta,
                    "model_change": change,
                    "rain": b.rain.sum(),
                    "snow": b.snow.sum(),
                    "inferred": b.p.sum() - delta,
                    "release": a.out.sum(),
                    "q1": b.q1.sum(min_count=len(a)),
                    "q5": b.q5.sum(min_count=len(a)),
                    "drift": delta - change,
                    "melt": a["melt"].sum(),
                    "freeze": a.freeze.sum(),
                    "solar": a.flux_solar.sum(),
                    "longwave": a.flux_longwave.sum(),
                    "wind": a.flux_wind.sum(),
                    "rain_heat": a.rain_heat.sum(),
                    "heat": a.heat.sum(),
                    "excess": a.excess.sum(),
                }
            )


def evaluate(x, y, key, all_ice, tabs):
    days = x.index.normalize()
    for ref, model in [
        ("manual", y.swe),
        ("depth", y.depth),
        ("counter", y.swe.groupby(days).transform("mean")),
    ]:
        mask = x[ref].notna()
        tabs["storage"].append(
            dict(case=key, reference=ref, **stats(model[mask], x.loc[mask, ref]))
        )
    eligible = complete(x).groupby(days).all()
    for name, mask in cohorts(x):
        for ref in ["q5", "q1"]:
            obs = x.loc[mask, ref]
            model = y.out[mask]
            tabs["flow"].append(
                dict(
                    case=key,
                    reference=ref,
                    sample=name,
                    obs_active=obs.ge(0.4).sum(),
                    sim_active=model.ge(0.4).sum(),
                    coincident=(obs.ge(0.4) & model.ge(0.4)).sum(),
                    empty=y.swe[mask].eq(0).sum(),
                    **stats(model, obs),
                )
            )
    for ref in ["q5", "q1"]:
        obs = x[ref].groupby(days).sum(min_count=24).loc[eligible]
        model = y.out.groupby(days).sum().loc[eligible]
        tabs["flow"].append(
            dict(case=key, reference=ref, sample="day24", **stats(model, obs))
        )
    for yr, g in x.groupby("season"):
        m = y.loc[g.index]
        obs = g.loc[g.index.hour == 12, "depth"]
        peak = obs.idxmax()
        after = obs.loc[peak:]
        bare = after[after == 0].index[0]
        assert after.loc[:bare].notna().all()
        remaining = m.swe.loc[after.index]
        zero = remaining[remaining.eq(0)].index
        first = zero.min()
        err = m.swe - g.manual
        valid = complete(g)
        q5 = (m.out - g.q5)[valid]
        q1 = (m.out - g.q1)[valid]
        cold = valid & g.dry & g.profile.eq("cold")
        spring = valid & g.index.month.isin([3, 4, 5])
        tabs["seasons"].append(
            {
                "case": key,
                "season": yr,
                "pits": g.manual.count(),
                "pit_abs": err.abs().sum(),
                "pit_bias": err.mean(),
                "pit_mae": err.abs().mean(),
                "obs_peak": g.manual.max(),
                "model_at_pit_peak": m.swe[g.manual.idxmax()],
                "depth_peak": peak,
                "observed_bare": bare,
                "model_bare": first,
                "lag_days": (first - bare).days,
                "covered_hours": len(q5),
                "flow5_abs": q5.abs().sum(),
                "flow1_abs": q1.abs().sum(),
                "flow5_mae": q5.abs().mean(),
                "flow1_mae": q1.abs().mean(),
                "cold_active": m.out[cold].ge(0.4).sum(),
                "spring_bias": (m.out - g.q5)[spring].mean(),
                "spring_hours": spring.sum(),
                "bare_spring": m.swe[spring].eq(0).sum(),
            }
        )
    if key in TRIALS:
        temperatures(x, y, key, all_ice, tabs)
        survey(x, y, key, tabs)
        for name, a in [
            ("all", y),
            ("dry_night", y[x.depth.gt(0) & x.dry & x.sw.eq(0)]),
            ("dry_day", y[x.depth.gt(0) & x.dry & x.sw.gt(20)]),
            ("rain", y[x.depth.gt(0) & x.rain.gt(0)]),
        ]:
            err = a.flux_tangent_error
            tabs["energy"].append(
                {
                    "case": key,
                    "sample": name,
                    "hours": len(a),
                    "exchange": a.flux_hours.sum(),
                    "solar": a.flux_solar.sum(),
                    "longwave": a.flux_longwave.sum(),
                    "wind": a.flux_wind.sum(),
                    "rain_heat": a.rain_heat.sum(),
                    "out": a.out.sum(),
                    "melt": a["melt"].sum(),
                    "freeze": a.freeze.sum(),
                    "atmosphere": a.heat.sum(),
                    "tangent_mm": err.sum(min_count=1),
                    "mean_error_w_m2": err.sum(min_count=1) * F / a.flux_hours.sum(),
                    "maximum_hour_w_m2": err.max() * F,
                    "worst_at": err.idxmax() if err.count() else None,
                }
            )


def dry_days(x, runs, tabs):
    # Anchor a full 24 h on the first hour above the field albedo screen.
    # Require dry conditions for the preceding night and ensuing 24 hours.
    rows = []
    light = x.index[x.sw.gt(20)]
    first = light[~light.normalize().duplicated()]
    locations = x.index.get_indexer(first)
    storage = pd.DataFrame({k: y.swe for k, y in runs.items()})
    for i in locations:
        g = x.iloc[i : i + 24]
        if (
            not x.dry.iloc[i]
            or len(g) != 24
            or (g.index[-1] - g.index[0]) != pd.Timedelta(hours=23)
            or not complete(g).all()
            or g.p.sum() > 0
        ):
            continue
        if x.index[i - 1] + pd.Timedelta(hours=1) != x.index[i]:
            continue
        common = storage.iloc[i - 1].gt(0).all()
        for k, y in runs.items():
            a = y.iloc[i : i + 24]
            stock = y.swe.iloc[i - 1]
            temp = y.temp.iloc[i - 1] if stock > 0 else np.nan
            rows.append(
                {
                    "case": k,
                    "season": g.season.iloc[0],
                    "start": g.index[0],
                    "all_ice": common,
                    "opening": stock,
                    "temp": temp,
                    "cold_content": -C * stock * temp if stock > 0 else 0,
                    "solar": a.flux_solar.sum(),
                    "longwave": a.flux_longwave.sum(),
                    "wind": a.flux_wind.sum(),
                    "melt": a["melt"].sum(),
                    "out": a.out.sum(),
                    "q1": g.q1.sum(),
                    "q5": g.q5.sum(),
                }
            )
    tabs["dawns"] = rows
    df = pd.DataFrame(rows)
    for tag, d in [("all", df), ("ice", df[df.all_ice])]:
        for k, g in d.groupby("case"):
            for ref in ["q1", "q5"]:
                a = g.set_index("start")
                tabs["following"].append(
                    dict(
                        case=k,
                        sample=tag,
                        reference=ref,
                        opening=a.opening.mean(),
                        temp=a.temp.mean(),
                        cold_content=a.cold_content.mean(),
                        **stats(a["melt"], a[ref]),
                    )
                )


def events(x, runs, tabs):
    days = x.index.normalize()
    counter = x.counter.groupby(days).first()
    daily = {k: v.swe.groupby(days).mean() for k, v in runs.items()}
    for start, last, a in windows(x):
        v = a.iloc[24:]
        prior = start.normalize() - pd.Timedelta(days=1)
        before = a.index[23]
        for source in ["q1", "q5", *TRIALS]:
            trial = source in runs
            q = runs[source].out if trial else x[source]
            interval = q.loc[v.index]
            pos = interval.ge(0.4)
            total = interval.sum()
            predicted = daily[source][prior] if trial else np.nan
            tabs["events"].append(
                {
                    "source": source,
                    "season": v.season.iloc[0],
                    "start": start,
                    "last": last,
                    "end": v.index[-1],
                    "hours": len(v),
                    "rain": v.rain.sum(),
                    "snow": v.snow.sum(),
                    "prior_counter": counter[prior],
                    "prior_model": predicted,
                    "opening": runs[source].swe[before] if trial else np.nan,
                    "volume": total,
                    "tail": interval.iloc[-24:].sum(),
                    "peak": interval.max(),
                    "peak_hour": interval.argmax() if total > 0 else np.nan,
                    "active": pos.sum(),
                    "ongoing": q[before] >= 0.4,
                    "first": pos.argmax() if pos.any() else np.nan,
                    "centroid": np.dot(np.arange(len(v)), interval) / total
                    if total > 0
                    else np.nan,
                }
            )
    e = pd.DataFrame(tabs["events"])
    g = e.groupby("start")
    all_ice = g.opening.min().gt(0)
    all_flow = g.centroid.count().eq(6)
    crossing = g["first"].count().eq(6) & ~g.ongoing.any()
    assert len(all_ice) == 308
    dual = e[e.source.eq("both")].set_index("start")
    good = dual.prior_counter.gt(0) & (
        dual.prior_model / dual.prior_counter - 1
    ).abs().le(0.10)
    for ref in ["q5", "q1"]:
        obs = e[e.source.eq(ref)].set_index("start")
        for k in TRIALS:
            model = e[e.source.eq(k)].set_index("start")
            matched = obs.prior_counter.gt(0) & (
                model.prior_model / obs.prior_counter - 1
            ).abs().le(0.10)
            for sample, mask in [
                ("all", all_ice | ~all_ice),
                ("ice", all_ice),
                ("combined_match", good),
                ("matched", matched),
            ]:
                for kpi in [
                    "volume",
                    "tail",
                    "active",
                    "peak",
                    "peak_hour",
                    "centroid",
                    "first",
                ]:
                    use = mask.copy()
                    if kpi == "first":
                        use &= crossing
                    if kpi in ["centroid", "peak_hour"]:
                        use &= all_flow
                    if use.any():
                        tabs["storms"].append(
                            dict(
                                sample=sample,
                                case=k,
                                reference=ref,
                                metric=kpi,
                                events=mask.sum(),
                                **stats(model.loc[use, kpi], obs.loc[use, kpi]),
                            )
                        )


def bootstrap(v):
    rng = np.random.default_rng(20261226)
    rows = []
    for weight, kpi in [
        ("pits", "pit_abs"),
        ("covered_hours", "flow1_abs"),
        ("covered_hours", "flow5_abs"),
        ("lag_days", "lag_days"),
    ]:
        if weight == "lag_days":
            g = v.pivot(index="season", columns="case", values=kpi).abs().dropna()
            n = np.ones(len(g))
        else:
            part = v[v[weight] > 0]
            g = part.pivot(index="season", columns="case", values=kpi)
            n = part.groupby("season")[weight].first().to_numpy()
        draws = rng.integers(len(g), size=(10000, len(g)))
        for before, after in itertools.combinations(TRIALS, 2):
            delta = (g[after] - g[before]).to_numpy()
            low, high = np.quantile(
                delta[draws].sum(axis=1) / n[draws].sum(axis=1), [0.025, 0.975]
            )
            rows.append(
                {
                    "metric": kpi,
                    "before": before,
                    "after": after,
                    "winters": len(n),
                    "improved": (delta < 0).sum(),
                    "change_mae": delta.sum() / n.sum(),
                    "low": low,
                    "high": high,
                }
            )
    save("paired", rows)


def matched(x, runs, ice, tabs):
    for k, y in runs.items():
        joint = ice & x.sw.eq(0) & x.dry & x.skin_ok & x.probes.notna()
        for ref in ("probes", "skin"):
            tabs["temperature"].append(
                dict(
                    case=k,
                    period="night",
                    reference=ref,
                    sample="joint",
                    eligible=joint.sum(),
                    **stats(y.temp[joint], x.loc[joint, ref]),
                )
            )
        # Compare the mass and depth of a pit in the same footprint.
        valid = x.manual.notna() & x.pit_depth.gt(0)
        for name, sel in [("paired", valid & ice), ("own", valid & y.swe.gt(0))]:
            o = x.loc[sel]
            m = y.loc[sel]
            tabs["density"].append(
                {
                    "case": k,
                    "sample": name,
                    "n": len(m),
                    "obs_swe": o.manual.mean(),
                    "model_swe": m.swe.mean(),
                    "obs_depth": o.pit_depth.mean(),
                    "model_depth": m.depth.mean(),
                    "obs_density": o.manual.sum() / o.pit_depth.sum(),
                    "model_density": m.swe.sum() / m.depth.sum(),
                    "density_mae": (o.manual / o.pit_depth - m.swe / m.depth)
                    .abs()
                    .mean(),
                }
            )
    # Compare the same observation times even when the calendar record changes.
    mask = x.manual.notna()
    pits = x.loc[mask, ["season", "manual", "counter", "pit_depth"]]
    for k, y in runs.items():
        pits[k] = y.loc[mask, "swe"]
    pits["interaction"] = pits.both - pits.longwave - pits.solar + pits.control
    save("surveys", pits.reset_index(names="time"))


def main(source, work):
    x = pd.read_parquet(work / "weather.parquet")
    x["probes"] = probes(source, x)
    check(source / "774237.tab", SOURCES["774237.tab"][1])
    pit = table(source / "774237.tab").iloc[:, 1]
    x["pit_depth"] = pit.set_axis(pit.index + pd.Timedelta(hours=12))
    x.to_parquet(work / "observed.parquet")
    runs = {k: pd.read_parquet(work / (k + ".parquet")) for k in TRIALS}
    all_ice = pd.DataFrame({k: y.swe for k, y in runs.items()}).gt(0).all(axis=1)
    tabs = {
        name: []
        for name in [
            "temperature",
            "density",
            "pits",
            "storage",
            "seasons",
            "energy",
            "flow",
            "dawns",
            "following",
            "events",
            "storms",
        ]
    }
    for key, y in runs.items():
        evaluate(x, y, key, all_ice, tabs)
    for key in REFS:
        evaluate(x, pd.read_parquet(work / (key + ".parquet")), key, all_ice, tabs)
    matched(x, runs, all_ice, tabs)
    dry_days(x, runs, tabs)
    events(x, runs, tabs)
    for name, rows in tabs.items():
        save(name, rows)
    seasons = pd.DataFrame(tabs["seasons"])
    bootstrap(seasons[seasons.case.isin(TRIALS)])


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
