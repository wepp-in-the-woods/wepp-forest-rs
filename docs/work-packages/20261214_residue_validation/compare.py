"""Compare routed outlet quantities to USGS. No parameters selected here."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
cc = here.parent / "20261214_cedar_calibration"
sys.path.insert(0, str(cc))
from score import CFS_TO_CMS, DAY_SECONDS, TEST, metrics

work = Path(sys.argv[1])
dest = Path(sys.argv[2])
dest.mkdir(exist_ok=True)
modes = ["current", "even"]
scores = []
totals = []
years = []
annual_rows = []


def save(df, name):
    df.to_csv(dest / f"{name}.csv", float_format="%.12g", index=False)


def obs(name):
    return pd.DataFrame(
        [x["properties"] for x in json.loads((work / name).read_text())["features"]]
    )


def model(site, year, element):
    index = pd.date_range("1980-01-01", f"{year}-12-31", name="date")
    d = pd.DataFrame(index=index)
    for mode in modes:
        raw = pd.read_csv(work / f"{site}_{mode}/routed/water_events.csv")
        assert raw.element.eq(element).all()
        assert np.array_equal(raw.year, index.year) and np.array_equal(
            raw.day, index.dayofyear
        )
        for key, col in [
            ("q", "volume_m3"),
            ("peak", "peak_m3_s"),
            ("sed", "outlet_sediment_kg"),
        ]:
            values = raw[col].to_numpy()
            assert np.isfinite(values).all() and (values >= 0).all()
            d[f"{mode}_{key}"] = values / DAY_SECONDS if key == "q" else values
    for key in ["q", "peak", "sed"]:
        c, e = d["current_" + key], d["even_" + key]
        ix = (c - e).abs().idxmax()
        a, b = (c.max(), e.max()) if key == "peak" else (c.sum(), e.sum())
        if key == "q":
            a *= DAY_SECONDS
            b *= DAY_SECONDS
        totals.append(
            {
                "site": site,
                "metric": key,
                "current": a,
                "even": b,
                "change_pct": 100 * (b / a - 1),
                "max_diff_date": ix.date(),
                "current_day": c[ix],
                "even_day": e[ix],
                "difference": e[ix] - c[ix],
            }
        )
    return d


def score(site, d, key, period):
    y = d["obs_" + key]
    assert len(y) and y.notna().all() and (y >= 0).all()
    err = []
    for mode in modes:
        s = d[mode + "_" + key]
        v = metrics(s, y)
        err.append((s - y).abs())
        scores.append(
            {
                "site": site,
                "metric": key,
                "period": period,
                "mode": mode,
                "n": len(y),
                "observed_mean": y.mean(),
                "mean": s.mean(),
                "bias_pct": v["bias_pct"],
                "mae": v["mae_cms"],
                "rmse": v["rmse_cms"],
                "kge": v["kge"],
                "nse": v["nse"],
                "r": v["r"],
                "observed_sum": y.sum() if key == "sed" else None,
                "model_sum": s.sum() if key == "sed" else None,
            }
        )
    for r in scores[-2:]:
        r.update(
            even_closer=(err[1] < err[0]).sum(), current_closer=(err[0] < err[1]).sum()
        )
    labels = d["year"] if period == "annual" else d.index.year
    for yr, g in d.groupby(labels):
        keep = labels != yr
        years.append(
            dict(
                site=site,
                metric=key,
                period=period,
                year=yr,
                n=len(g),
                **{
                    m + "_omit_rmse": np.sqrt((err[i][keep] ** 2).mean())
                    for i, m in enumerate(modes)
                },
                **{
                    mode + "_" + stat: val
                    for mode in ["obs", *modes]
                    for stat, val in [
                        ("mean", g[mode + "_" + key].mean()),
                        ("max", g[mode + "_" + key].max()),
                        ("mae", (g[mode + "_" + key] - g["obs_" + key]).abs().mean()),
                        (
                            "rmse",
                            np.sqrt(
                                ((g[mode + "_" + key] - g["obs_" + key]) ** 2).mean()
                            ),
                        ),
                    ]
                },
            )
        )


def cedar():
    d = model("cedar", 2003, 1235)
    ref = pd.read_csv(cc / "frost/daily.csv", index_col=0, parse_dates=[0])
    assert d.index.equals(ref.index)
    d["prior_calibrated_q"] = ref.Calibrated
    d["obs_q"] = ref.Observed
    d["estimated"] = ref.estimated
    for mode in modes:
        state = pd.read_csv(
            work / f"cedar_{mode}/states.csv", index_col=0, parse_dates=[0]
        )
        assert state.index.equals(d.index)
        d = d.join(state.add_prefix(mode + "_"))
    readings = pd.read_csv(
        work / "observations.csv", parse_dates=["utc"], keep_default_na=False
    ).set_index("utc")
    assert readings.status.eq("Approved").all() and readings.flag.eq("None").all()
    assert readings.index.is_unique and readings.index.equals(
        readings.index.floor("30min")
    )
    z = readings.cfs.tz_convert("America/Los_Angeles") * CFS_TO_CMS
    grouped = z.resample("D").agg(["count", "max", "mean"])
    expected = pd.date_range(
        grouped.index.min(),
        grouped.index.max() + pd.DateOffset(days=1),
        freq="30min",
        inclusive="left",
    )
    grouped["expected"] = pd.Series(1, index=expected).resample("D").sum()
    grouped.index = grouped.index.tz_localize(None)
    d["readings"] = grouped["count"]
    d["expected"] = grouped["expected"]
    complete = grouped["count"] == grouped.expected
    d["obs_peak"] = grouped["max"].where(complete)
    d["sample_mean"] = grouped["mean"].where(complete)
    test = d.loc[TEST]
    assert len(test) == 3194
    for name, g in [
        ("validation", test),
        ("winter", test[test.index.month.isin([12, 1, 2])]),
        ("ice", test[test.current_frozen_mm > 0]),
        ("nonestimated", test[test.estimated == 0]),
    ]:
        score("cedar", g, "q", name)
    peaks = test.dropna(subset=["obs_peak"])
    high = peaks[peaks.obs_peak >= peaks.obs_peak.quantile(0.95)]
    print(
        "complete",
        len(peaks),
        "mean abs check",
        (peaks.obs_q - peaks.sample_mean).abs().mean(),
        "p95",
        peaks.obs_peak.quantile(0.95),
    )
    score("cedar", peaks, "peak", "complete")
    score("cedar", high, "peak", "upper5")
    score("cedar", peaks[peaks.estimated == 0], "peak", "nonestimated")
    score(
        "cedar",
        test.loc[test.index.intersection(high.index + pd.Timedelta(days=1))],
        "q",
        "following",
    )
    # Use disjoint three-day windows around the highest observed peaks.
    storms = []
    for date in high.obs_peak.sort_values(ascending=False, kind="stable").index:
        if any(abs((date - r["date"]).days) < 3 for r in storms):
            continue
        g = peaks.loc[date - pd.Timedelta(days=1) : date + pd.Timedelta(days=1)]
        if len(g) != 3 or g.obs_peak.max() != g.obs_peak[date]:
            continue
        storms.append(
            dict(
                date=date,
                obs_peak=g.obs_peak.max(),
                **{m + "_peak": g[m + "_peak"].max() for m in modes},
                **{m + "_day": g[m + "_peak"].idxmax().date() for m in modes},
            )
        )
    events = pd.DataFrame(storms).set_index("date").sort_index()
    score("cedar", events, "peak", "storm")
    save(events.reset_index(), "storms")
    water_year(d, "cedar", 1996, 2003)
    save(d.reset_index(), "cedar")


def water_year(d, site, first, last):
    annual = obs("peaks.json" if site == "cedar" else site + "-peaks.json")
    annual = annual[
        (annual.parameter_code == "00060") & annual.water_year.between(first, last)
    ].sort_values("water_year")
    assert (
        len(annual) == last - first + 1
        and annual.qualifier.isna().all()
        and annual.unit_of_measure.eq("ft^3/s").all()
    )
    rows = []
    for p in annual.itertuples():
        g = d.loc[f"{p.water_year - 1}-10-01" : f"{p.water_year}-09-30"]
        rows.append(
            dict(
                site=site,
                year=p.water_year,
                date=pd.Timestamp(p.time),
                obs_peak=float(p.value) * CFS_TO_CMS,
                **{m + "_peak": g[m + "_peak"].max() for m in modes},
                **{m + "_date": g[m + "_peak"].idxmax().date() for m in modes},
            )
        )
    a = pd.DataFrame(rows).set_index("date")
    annual_rows.extend(rows)
    score(site, a, "peak", "annual")


def sediment(site, year, element):
    d = model(site, year, element)
    for param, key, unit, factor in [
        ("80155", "sed", "tons/day", 907.18474),
        ("00060", "q", "ft^3/s", CFS_TO_CMS),
    ]:
        t = obs(f"{site}-{param}.json")
        assert (
            t.monitoring_location_id.eq("USGS-" + site).all()
            and t.parameter_code.eq(param).all()
        )
        assert (
            t.unit_of_measure.eq(unit).all() and t.approval_status.eq("Approved").all()
        )
        assert t.time.is_unique and all(x in [None, ["ESTIMATED"]] for x in t.qualifier)
        t.index = pd.to_datetime(t.time)
        d["obs_" + key] = t.value.astype(float) * factor
        d["est_" + key] = t.qualifier.notna().astype(int)
    g = d.loc["1982-01-01" : f"{year}-09-29"]
    assert g[["obs_sed", "obs_q"]].notna().all().all()
    score(site, g, "q", "overlap")
    score(site, g, "sed", "overlap")
    large = g.obs_sed >= g.obs_sed.quantile(0.95)
    score(site, g[large], "sed", "upper5")
    # Buffer high-load days by one day on both sides, counting overlaps once.
    window = (
        large | large.shift(1, fill_value=False) | large.shift(-1, fill_value=False)
    )
    score(site, g[window], "sed", "buffered")
    water_year(d, site, 1983, year)
    save(d.reset_index(), site)


cedar()
sediment("10336660", 1992, 892)
sediment("14139800", 1986, 1161)
save(pd.DataFrame(annual_rows), "water_year")
save(pd.DataFrame(scores), "scores")
save(pd.DataFrame(totals), "totals")
save(pd.DataFrame(years), "years")
