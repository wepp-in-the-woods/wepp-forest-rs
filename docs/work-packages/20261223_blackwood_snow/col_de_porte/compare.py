"""Use observed support for every arm. Keep dry, storm and seasonal tests separate."""

import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import ARMS, CASES, save

SOURCES = ["q1", "q5", *ARMS]


def complete(a):
    return a.depth.gt(0) & a.q1.notna() & a.q5.notna()


def rates(x):
    return x[["q1", "q5"] + [m + "_out" for m in ARMS]].set_axis(SOURCES, axis=1)


def stats(model, obs):
    delta = model - obs
    t = delta.abs().idxmax()
    return {
        "n": len(obs),
        "observed": obs.mean(),
        "simulated": model.mean(),
        "bias": delta.mean(),
        "mae": delta.abs().mean(),
        "rmse": np.sqrt(delta.pow(2).mean()),
        "largest_at": t,
        "maximum": abs(delta[t]),
        "obs_at": obs[t],
        "sim_at": model[t],
        "obs_sum": obs.sum(),
        "sim_sum": model.sum(),
    }


def windows(x):
    # Split on 24 consecutive rain-free hours. Include the first 24 hours
    # after the last rain and demand complete coverage for the antecedent.
    wet = x.index[x.rain > 0].to_series()
    for _, event in wet.groupby(wet.diff().gt(pd.Timedelta(hours=24)).cumsum()):
        lo, hi = event.iloc[[0, -1]]
        a = x.loc[lo - pd.Timedelta(hours=24) : hi + pd.Timedelta(hours=24)]
        if len(a) == 49 + (hi - lo) // pd.Timedelta(hours=1) and complete(a).all():
            yield lo, hi, a


def lag(t, lo):
    return int((t - lo) / pd.Timedelta(hours=1))


def events(x, case, tabs):
    out = []
    for lo, hi, a in windows(x):
        v = a.iloc[24:]
        y = rates(v)
        pre = rates(a.iloc[23:24]).iloc[0]
        for source, q in y.items():
            positive = q >= 0.4  # same descriptive bin as the observational study
            j = source in ARMS
            entry = a.iloc[23][source + "_swe"] if j else np.nan
            out.append(
                {
                    "case": case,
                    "season": v.season.iloc[0],
                    "start": lo,
                    "last_rain": hi,
                    "end": v.index[-1],
                    "source": source,
                    "n": len(q),
                    "opening_swe": entry,
                    "rain": v.rain.sum(),
                    "snow": v.snow.sum(),
                    "volume": q.sum(),
                    "peak": q.max(),
                    "peak_hour": lag(q.idxmax(), lo) if q.max() > 0 else np.nan,
                    "first_hour": lag(positive.idxmax(), lo)
                    if positive.any()
                    else np.nan,
                    "active": positive.sum(),
                    "tail": q.iloc[-24:].sum(),
                    "ongoing": (pre[source] >= 0.4),
                    "centroid": np.dot(q, np.arange(len(q))) / q.sum()
                    if q.sum() > 0
                    else np.nan,
                }
            )
    tabs["events"].extend(out)
    t = pd.DataFrame(out).set_index(["start", "source"]).sort_index()
    for ref in ["q5", "q1"]:
        ob = t.xs(ref, level=1)
        for m in ARMS:
            sim = t.xs(m, level=1)
            for k in [
                "volume",
                "peak",
                "tail",
                "active",
                "first_hour",
                "peak_hour",
                "centroid",
            ]:
                ok = ob[k].notna() & sim[k].notna()
                if k == "first_hour":
                    ok &= ~ob.ongoing
                tabs["storms"].append(
                    dict(
                        case=case,
                        arm=m,
                        ref=ref,
                        metric=k,
                        events=len(ob),
                        already_active=ob.ongoing.sum(),
                        detected=((ob.active > 0) & (sim.active > 0)).sum(),
                        miss=((ob.active > 0) & (sim.active == 0)).sum(),
                        false_alarm=((ob.active == 0) & (sim.active > 0)).sum(),
                        **stats(sim[k][ok], ob[k][ok]),
                    )
                )


def sample(x):
    ok = complete(x)
    yield "snow", ok
    yield "rain", ok & x.rain.gt(0)
    yield "dry", ok & x.dry
    for k in ["cold", "mixed", "near"]:
        yield "dry_" + k, ok & x.dry & x.profile.eq(k)
    yield "cold_rain", ok & x.rain.gt(0) & x.profile.eq("cold")
    yield "buried", ok & x.profile.ne("missing")
    yield "winter", ok & x.index.month.isin([12, 1, 2])
    yield "spring", ok & x.index.month.isin([3, 4, 5])
    # Secondary comparison on the intersection of all four entering packs.
    yield (
        "dry_all_ice",
        ok
        & x.dry
        & x[[m + "_swe" for m in ARMS]].shift().gt(0).all(axis=1)
        & ~x["first"],
    )


def score(x, case, tabs):
    y = rates(x)
    for name, mask in sample(x):
        v = y.loc[mask]
        for ref in ["q5", "q1"]:
            for m in ARMS:
                passed = v[m].ge(0.4)
                obs = v[ref].ge(0.4)
                tabs["hourly"].append(
                    dict(
                        case=case,
                        sample=name,
                        arm=m,
                        ref=ref,
                        observed_ge04=obs.sum(),
                        model_ge04=passed.sum(),
                        hits=(obs & passed).sum(),
                        empty_end=x.loc[mask, m + "_swe"].eq(0).sum(),
                        **stats(v[m], v[ref]),
                    )
                )
    groups = x.index.normalize()
    eligible = complete(x).groupby(groups).all()
    daily = y.groupby(groups).sum(min_count=24).loc[eligible]
    dry = x.p.groupby(groups).sum().eq(0).loc[eligible]
    for group, v in [("snow_day", daily), ("dry_day", daily.loc[dry])]:
        for ref in ["q5", "q1"]:
            for m in ARMS:
                tabs["daily"].append(
                    dict(case=case, sample=group, arm=m, ref=ref, **stats(v[m], v[ref]))
                )
    for ref in ["manual", "counter", "depth"]:
        sel = x[ref].notna()
        obs = x.loc[sel, ref]
        for m in ARMS:
            if m == "gate" and ref == "depth":
                continue
            predicted = x.loc[sel, m + ("_swe" if ref != "depth" else "_depth")]
            if ref == "counter":
                # Daily integrated cosmic-ray estimate.
                predicted = x[m + "_swe"].groupby(groups).transform("mean")[sel]
            tabs["storage"].append(
                dict(case=case, arm=m, ref=ref, **stats(predicted, obs))
            )
    # Store excursions
    # and length of observation support even when a model is already bare.
    for yr, a in x.groupby("season"):
        q = rates(a[complete(a)])
        cold = a[complete(a) & a.dry & a.profile.eq("cold")]
        for m in ARMS:
            nd = a[m + "_swe"]
            mask = a.depth.gt(0)
            dates = nd[nd.gt(0)].index
            tabs["seasons"].append(
                {
                    "case": case,
                    "season": yr,
                    "arm": m,
                    "survey_n": a.manual.count(),
                    "survey_mae": (nd - a.manual).abs().mean(),
                    "survey_sum_error": (nd - a.manual).abs().sum(),
                    "survey_bias": (nd - a.manual).mean(),
                    "observed_peak_manual": a.manual.max(),
                    "peak_at_manual_dates": nd[a.manual.notna()].max(),
                    "peak_sim": nd.max(),
                    "last_model_snow": dates[-1],
                    "hours": len(q),
                    "observed_snow_hours": mask.sum(),
                    "bare_when_snow": (mask & nd.eq(0)).sum(),
                    "flow_abs_error": (q[m] - q.q5).abs().sum(),
                    "observed5": q.q5.sum(),
                    "model": q[m].sum(),
                    "cold_hours": len(cold),
                    "cold_mm": cold[m + "_out"].sum(),
                    "cold_q5": cold.q5.sum(),
                }
            )


def heat(x, case, tabs):
    # Forest dry heat components in mm equivalent at a 0 °C surface.
    # Check the coefficient reconstruction in binary64 against WINTER arithmetic.
    wind = x.wind * 3600 / 1609
    t = x.air * 1.8
    solar = 25.4 * 0.0607 * x.rad * (1 - x.alpha) / 0.5
    air = 25.4 * 0.025 * t / 24
    sky = -25.4 * 0.84 * (1 - x.cloud) / 24
    windheat = pd.Series(
        25.4
        / 24
        * np.where(
            wind > 0,
            0.0084 * wind * (0.22 * t + 0.78 * x.dew * 1.8) * 1.57 * 10 ** (-1 / 6),
            0.045 * t,
        ),
        index=x.index,
    )
    rain = 25.4 * 0.007 * (x.rain / 1000 * 39.37) * np.where(x.dew > 0, x.dew * 1.8, t)
    scale = solar.abs() + air.abs() + sky.abs() + windheat.abs()
    assert (
        (x.q0 - (solar + air + sky + windheat)).abs()
        <= 16 * np.finfo("f4").eps * (scale + x.k * (x.air.abs() + x.dew.abs()) + 1)
    ).all()
    np.testing.assert_allclose(x.rain_heat, rain, rtol=4 * np.finfo("f4").eps)
    for key, mask in sample(x):
        a = x.loc[mask]
        tabs["heat"].append(
            {
                "case": case,
                "sample": key,
                "n": len(a),
                "solar": solar[mask].mean(),
                "thermal": air[mask].mean(),
                "sky": sky[mask].mean(),
                "wind_dew": windheat[mask].mean(),
                "rain": rain[mask].mean(),
                "q0": a.q0.mean(),
                "observed_alpha": a.albedo.mean(),
                "sw_fraction": a.sw[a.albedo.notna()].sum() / a.sw.sum(),
                "bulk_heat": a.bulk_heat.mean(),
                "bulk_melt": a.bulk_melt.mean(),
                "bulk_freeze": a.bulk_freeze.mean(),
                "q5": a.q5.mean(),
                "bulk_delivery": a.bulk_out.mean(),
                "bulk_absent": a.bulk_swe.eq(0).sum(),
            }
        )


def paired(seasons):
    # Resample all years with both observations and paired predictions.
    rng = np.random.default_rng(20261226)
    out = []
    for metric, weight in [
        ("survey_sum_error", "survey_n"),
        ("flow_abs_error", "hours"),
    ]:
        z = seasons[seasons[weight] > 0]
        wide = z.pivot(index="season", columns=["case", "arm"], values=metric)
        n = z.groupby("season")[weight].first().to_numpy()
        draws = rng.integers(0, len(n), size=(10000, len(n)))
        for case in CASES:
            for m in ARMS:
                for refcase, ref in [(case, "bulk"), ("hourly", m)]:
                    if (refcase, ref) == (case, m):
                        continue
                    v = (wide[case, m] - wide[refcase, ref]).to_numpy()
                    boot = v[draws].sum(axis=1) / n[draws].sum(axis=1)
                    low, high = np.quantile(boot, [0.025, 0.975])
                    out.append(
                        {
                            "metric": metric,
                            "case": case,
                            "arm": m,
                            "refcase": refcase,
                            "reference": ref,
                            "seasons": len(n),
                            "improved": (v < 0).sum(),
                            "delta_mae": v.sum() / n.sum(),
                            "low": low,
                            "high": high,
                        }
                    )
    save("intervals", out)


def common(ev):
    # Fix the opening-snow strata and the timing denominators across
    # all weather variants as well as all calculations and collectors.
    starts = ev.groupby("start")
    ice = starts.opening_swe.min().gt(0)
    centroid = starts.centroid.count().eq(starts.size())
    onset = starts.first_hour.count().eq(starts.size()) & ~starts.ongoing.any()
    rows = []
    for name, mask in [("all", ice | ~ice), ("ice", ice), ("bare_some", ~ice)]:
        panel = ev[ev.start.isin(ice.index[mask])]
        for (case, source), v in panel.groupby(["case", "source"]):
            v = v.set_index("start")
            flowing = v.loc[centroid]
            crossed = v.loc[onset]
            rows.append(
                {
                    "sample": name,
                    "case": case,
                    "source": source,
                    "n": len(v),
                    "volume": v.volume.mean(),
                    "peak": v.peak.mean(),
                    "tail": v["tail"].mean(),
                    "active": v.active.mean(),
                    "flowing_n": len(flowing),
                    "centroid": flowing.centroid.mean(),
                    "peak_hour": flowing.peak_hour.mean(),
                    "crossed_n": len(crossed),
                    "first_hour": crossed.first_hour.mean(),
                }
            )
    save("common", rows)


def surveys(x, case, tabs):
    for yr, a in x.groupby("season"):
        times = a.manual.dropna().index
        for lo, hi in itertools.pairwise(times):
            v = a.loc[lo:hi].iloc[1:]
            y = rates(v)
            for src, q in y.items():
                stock = a.manual if src in ("q1", "q5") else a[src + "_swe"]
                release = q.sum(min_count=len(q))
                tabs["survey_intervals"].append(
                    {
                        "case": case,
                        "season": yr,
                        "start": lo,
                        "end": hi,
                        "source": src,
                        "hours": len(q),
                        "missing": q.isna().sum(),
                        "opening": stock[lo],
                        "rain": v.rain.sum(),
                        "snow": v.snow.sum(),
                        "release": release,
                        "closing": stock[hi],
                        "residual": stock[lo] + v.p.sum() - release - stock[hi],
                    }
                )


def main(work):
    tabs = {
        s: []
        for s in [
            "survey_intervals",
            "events",
            "storms",
            "seasons",
            "hourly",
            "daily",
            "storage",
            "heat",
        ]
    }
    for case in CASES:
        x = pd.read_parquet(work / (case + ".parquet"))
        score(x, case, tabs)
        events(x, case, tabs)
        surveys(x, case, tabs)
        heat(x, case, tabs)
    for name, rows in tabs.items():
        save(name, rows)
    common(pd.DataFrame(tabs["events"]))
    paired(pd.DataFrame(tabs["seasons"]))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
