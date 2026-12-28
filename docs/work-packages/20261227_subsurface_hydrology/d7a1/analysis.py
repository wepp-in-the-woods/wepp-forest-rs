"""D7a1 reductions. Keep incoming hillslope delivery separate from routed discharge."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from groundwater import (
    AREA,
    CAL,
    D7,
    HERE,
    REPLAYS,
    SURVEY,
    K,
    case_path,
    release,
    save,
    table,
)

sys.path.insert(0, str(D7))
from scores import MM, blocks, ref, skill

PERIODS = {
    "1989–2005": (CAL.year >= 1989) & (CAL.year <= 2005),
    "1980–2025": np.ones(len(CAL), bool),
}
SEASONS = {"winter": [11, 12, 1, 2, 3], "spring": [4, 5, 6, 7], "late": [8, 9, 10]}
GAUGE = pd.read_csv(D7 / "daily.csv", index_col="date", parse_dates=True)
assert GAUGE.index.equals(CAL)
OBS = GAUGE.obs


def dry_mask(d25):
    # Eight measured dates within the same August or September.
    return (
        CAL.month.isin([8, 9])
        & (CAL.day > 7)
        & (d25.liquid.rolling(7).max() == 0)
        & (GAUGE.estimated.rolling(8).sum() == 0)
    )


def recession(q, dry):
    start = q.shift(7)
    ratio = q[dry & (start > 0)] / start[dry & (start > 0)]
    return {
        "dry_n": len(ratio),
        "dry_median_m3s": q[dry].median(),
        "retained_7d": ratio.median(),
        "apparent_b": 1 - ratio.median() ** (1 / 7),
    }


def sweep(src, work):
    d25 = pd.read_parquet(case_path(src, "D25") / "all.parquet")
    dry = dry_mask(d25)
    rows = []
    for key, x in [
        ("D25", d25),
        ("uniform", pd.read_parquet(work / "land.parquet")),
        ("Survey", pd.read_parquet(work / "survey_land.parquet")),
    ]:
        rates = np.arange(10, 101) / 1000
        # The common b makes this aggregation linear before HBP quantization.
        base = release(
            np.broadcast_to(x.deep.to_numpy()[:, None], (len(CAL), len(rates))), rates
        )
        for b, v in zip(rates, base.T, strict=True):
            q = (x.surface + x.lateral + v) / MM
            gw = v * (1 / b - 1)
            np.testing.assert_allclose(x.deep - v, np.diff(gw, prepend=0), atol=1e-10)
            m = PERIODS["1989–2005"]
            rows.append(
                {
                    "source": key,
                    "b": b,
                    "half_days": np.log(0.5) / np.log1p(-b),
                    "mean_lag_days": 1 / b - 1,
                    "base_1989_2005": v[m].sum() / 17,
                    "base_pct_1989_2005": 100 * v[m].sum() / (q[m].sum() * MM),
                    "base_mm_y": v.sum() / 46,
                    "closing_mm": gw[-1],
                    "late_mm": v[CAL.month.isin([8, 9, 10])].sum() / 46,
                    **skill(q, OBS),
                    **recession(q, dry),
                }
            )
    s = save("sweep", rows, HERE)
    for key, z in s.groupby("source"):
        print("Before channel routing", key)
        print(z.loc[z.joint.idxmax()].to_string())


def route_data(path):
    out = path / "out"
    t = table(out / "interchange/chanwb.parquet", ["Elmt_ID", "Outflow (m^3)"], CAL)
    assert (t["Elmt_ID"] == 916).all() and t["Elmt_ID"].shape == (len(CAL), 1)
    y = pd.DataFrame({"q": t["Outflow (m^3)"][:, 0] / 86400}, index=CAL)
    terms = ["Base", "Surf", "UpStrmQ", "Q"]
    z = table(
        out / "interchange/chnwb.parquet",
        ["wepp_id", "Area (m^2)", *[k + " (mm)" for k in terms]],
        CAL,
    )
    assert (z["wepp_id"] == np.arange(1, 316)).all()
    a = z["Area (m^2)"]
    assert (a == a[0]).all()
    for name, key in zip(["admitted", "reach", "up", "plane"], terms, strict=True):
        y[name] = (z[key + " (mm)"] * a[0]).sum(axis=1) / AREA
    y["exchange"] = y.plane - y.up
    l = pd.read_csv(out / "sediment_budget.csv")
    assert (l.year == CAL.year).all() and (l.day == CAL.day_of_year).all()
    y[["unmet_m3", "water_residual_m3"]] = l[
        ["unmet_m3", "water_residual_m3"]
    ].to_numpy()
    assert np.isfinite(y).all().all() and y.q.min() >= 0
    return y


def closure(key, x, b):
    gw = x.base * (1 / b - 1)
    gap = x.deep - x.base - gw.diff().fillna(gw)
    snow = x.precip - x.liquid - x.swe.diff().fillna(x.swe)
    plane = x.liquid - (x.carry + x.soil).diff() - x.et - x.deep - x.surface - x.lateral
    stream = (x.delivery + x.exchange - x.reach.diff()) * AREA / 1000 - x.q * 86400
    passed = x.surface + x.lateral - x.wat_surface - x.wat_lateral
    return {
        "model": key,
        "end_storage_mm": gw.iloc[-1],
        "gw_max_mm": gap.abs().max(),
        "gw_sum_mm": gap.sum(),
        "snow_max_mm": snow.abs().max(),
        "snow_sum_mm": snow.sum(),
        "hill_remainder_mm": plane.sum(),
        "pass_max_mm": passed.abs().max(),
        "admission_max_mm": (x.base - x.admitted).abs().max(),
        "admission_sum_mm": (x.base - x.admitted).sum(),
        "route_max_m3": stream.abs().max(),
        "route_sum_m3": stream.sum(),
        "solver_sum_m3": x.water_residual_m3.sum(),
        "unmet_m3": x.unmet_m3.sum(),
    }


def timing(x, obs):
    # Signed centroid error in calendar days on each complete Jan–Jul hydrograph.
    sel = x.index.month <= 7

    def centroid(series):
        z = series[sel]
        g = z.index.year
        return (z * z.index.day_of_year).groupby(g).sum() / z.groupby(g).sum()

    diff = centroid(x) - centroid(obs)
    return {"center_days": diff.mean(), "center_mae_days": diff.abs().mean()}


def sensitivity(frames):
    """Omit dates at scoring time only. Keep their effects on later states."""
    windows = {
        "measured": ~GAUGE.estimated,
        "omit_top_week": ~CAL.isin(pd.date_range("1996-12-29", "1997-01-04")),
        **{f"omit_{year}": CAL.year != year for year in CAL.year.unique()},
    }
    rows = [
        {
            "window": label,
            "model": key,
            "days": mask.sum(),
            **skill(x.q[mask], OBS[mask]),
        }
        for label, mask in windows.items()
        for key, x in frames.items()
    ]
    save("sensitivity", rows, HERE)


def evaluate(src, work, rates):
    d25 = case_path(src, "D25")
    baseline = pd.read_parquet(d25 / "all.parquet")
    dry = dry_mask(baseline)
    observed = [
        {"period": period, **recession(OBS[m], dry[m])} for period, m in PERIODS.items()
    ]
    save("observed", observed, HERE)
    native = pd.read_parquet(work / "native.parquet")
    native["q"] = GAUGE.F
    np.testing.assert_allclose(baseline.q, GAUGE.D25)
    frames = {"F": native, "D25": baseline}
    ledgers = [closure("D25", baseline, 0.04)]
    half = pd.read_csv(D7 / "blocks.csv")[["event", "start", "observed", "D25"]]
    land = pd.read_parquet(work / "land.parquet")
    for rate in rates:
        if rate == "source":
            key, rate = "Survey", "0.04"
            path = work / SURVEY
            hydrology = pd.read_parquet(work / "survey_land.parquet")
        else:
            key = f"B{round(float(rate) * 1000):03d}"
            path = work / ("k" + K + "-b" + rate)
            hydrology = land
        b = float(rate)
        # Midnight carry can shift reported precipitation between adjacent dates.
        np.testing.assert_allclose(
            hydrology.precip.groupby(CAL.year).sum(),
            baseline.precip.groupby(CAL.year).sum(),
        )
        x = hydrology.join(route_data(path))
        if rate != "0.04":
            x["base"] = (
                np.fromfile(path / "release.f64", dtype="<f8")
                .reshape(len(CAL), 601)
                .sum(axis=1)
                * 1000
                / AREA
            )
        x["delivery"] = x.surface + x.lateral + x.base
        x["gw"] = x.base * (1 / b - 1)
        entry = closure(key, x, b)
        delta = x.precip - baseline.precip
        day = delta.abs().idxmax()
        entry.update(
            p_max_date=day.date(),
            d25_p_mm=baseline.precip[day],
            case_p_mm=x.precip[day],
            p_sum_change_mm=delta.sum(),
        )
        ledgers.append(entry)
        frames[key] = x
        h = blocks(path, key, x)
        assert pd.to_datetime(half.start).equals(pd.to_datetime(h.start))
        half[key] = h[key]
    sensitivity(frames)
    save("closure", ledgers, HERE)
    save("half", half, HERE)
    storms = []
    for event, z in half.groupby("event"):
        for k in half.columns[3:]:
            storms.append(
                {
                    "event": event,
                    "model": k,
                    "observed": z.observed.max(),
                    "peak": z[k].max(),
                    "lag_h": (np.argmax(z[k]) - np.argmax(z.observed)) / 2,
                    "obs_m3": z.observed.sum() * 1800,
                    "sim_m3": z[k].sum() * 1800,
                }
            )
    save("storms", storms, HERE)
    rows, monthly, years, floods = [], [], [], []
    daily = GAUGE[["obs", "estimated"]].copy()
    daily["deep"] = land.deep
    daily["surface"] = land.surface
    daily["lateral"] = land.lateral
    for key, x in frames.items():
        daily[key] = x.q
        daily[key + "_base"] = x.base
        if key == "Survey":
            for term in ("deep", "surface", "lateral"):
                daily["Survey_" + term] = x[term]
        z = ref.peaks(pd.DataFrame({"sim": x.q, "obs": OBS}), "blackwood", "full")
        z = z[z.pool == "all"].copy()
        assert len(z) == 50
        z["model"] = key
        floods.append(z)
        extra = {
            "peak_mae": (z.best - z.obs).abs().mean(),
            "week_mae_Mm3": (z.sim7 - z.obs7).abs().mean() / 1e6,
            "peak_lag_mae": z.lag.abs().mean(),
        }
        for period, m in PERIODS.items():
            t = x[m]
            o = OBS[m]
            n = t.index.year.nunique()
            volumes = {
                k: t[k].sum() / n
                for k in [
                    "surface",
                    "lateral",
                    "base",
                    "delivery",
                    "deep",
                    "et",
                    "exchange",
                    "precip",
                    "liquid",
                ]
                if k in t
            }
            fractions = {
                k + "_pct": 100 * volumes[k] / volumes["delivery"]
                for k in ["surface", "lateral", "base"]
            }
            monthly_stats = skill(t.q.resample("MS").mean(), o.resample("MS").mean())
            seasonal = {}
            for season, months in SEASONS.items():
                dates = t.index.month.isin(months)
                seasonal[season + "_mm"] = t.q[dates].sum() * MM / n
                seasonal[season + "_obs_mm"] = o[dates].sum() * MM / n
                seasonal[season + "_base_mm"] = t.base[dates].sum() / n
            rows.append(
                {
                    "model": key,
                    "period": period,
                    **volumes,
                    **fractions,
                    "base_Mm3": volumes["base"] * AREA / 1e9,
                    "outlet_mm": t.q.sum() * MM / n,
                    "obs_mm": o.sum() * MM / n,
                    **skill(t.q, o),
                    "monthly_nse": monthly_stats["nse"],
                    "monthly_kge": monthly_stats["kge"],
                    **seasonal,
                    **timing(t.q, o),
                    **recession(t.q, dry[m]),
                    **(extra if n == 46 else {}),
                }
            )
        for month, t in x.groupby(CAL.month):
            monthly.append(
                {
                    "model": key,
                    "month": month,
                    "q": t.q.mean(),
                    "obs": OBS[t.index].mean(),
                    "q_mm": t.q.sum() * MM / 46,
                    "obs_mm": OBS[t.index].sum() * MM / 46,
                    **{
                        k: t[k].sum() / 46
                        for k in [
                            "surface",
                            "lateral",
                            "base",
                            "delivery",
                            "deep",
                            "et",
                        ]
                        if k in t
                    },
                }
            )
        for year, t in x.groupby(CAL.year):
            years.append(
                {
                    "model": key,
                    "year": year,
                    "q_mm": t.q.sum() * MM,
                    "obs_mm": OBS[t.index].sum() * MM,
                    "base_pct": 100 * t.base.sum() / t.delivery.sum(),
                    **{
                        k: t[k].sum()
                        for k in [
                            "surface",
                            "lateral",
                            "base",
                            "delivery",
                            "deep",
                            "et",
                        ]
                        if k in t
                    },
                }
            )
    for name, values in [
        ("monthly", monthly),
        ("years", years),
        ("floods", pd.concat(floods)),
        ("daily", daily.reset_index()),
    ]:
        save(name, values, HERE)
    print(
        save("results", rows, HERE)[
            [
                "model",
                "period",
                "base",
                "base_pct",
                "delivery",
                "joint",
                "nse",
                "kge",
                "dry_median_m3s",
                "center_days",
            ]
        ].to_string(index=False)
    )
    print("Observed", recession(OBS, dry))


if __name__ == "__main__":
    src, work = (Path(p).resolve() for p in sys.argv[1:3])
    if sys.argv[3] == "sweep":
        sweep(src, work)
    elif sys.argv[3] == "evaluate":
        evaluate(
            src,
            work,
            sys.argv[4:] or [*sorted(["0.04", "0.031", *REPLAYS], key=float), "source"],
        )
    else:
        raise ValueError(sys.argv[3])
