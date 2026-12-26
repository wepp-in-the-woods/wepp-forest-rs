"""Offline radiation attribution on fixed Col de Porte snow and weather histories."""

import itertools
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
REPLAY = ROOT.parent / "col_de_porte"
sys.path.insert(0, str(REPLAY))
# isort: split
from replay import C, opening

SIGMA = 5.670374419e-8  # Stefan–Boltzmann constant, W m−2 K−4
FREEZE = 273.15
BLACK = SIGMA * FREEZE**4
F = 333400 / 3600  # W/m² for one mm/h melt equivalent using the trial's latent heat
B = 25.4 / 24 * 0.025 * 1.8 * F  # empirical longwave sensitivity, W/m²/K
CLEAR = 25.4 / 24 * 0.84 * F  # maximum empirical clear-sky deduction, W/m²
CASES = ["hourly", "reflection"]
# CDP uses unity emissivity for its brightness temperatures. Lower limit
# from Dozier & Warren (1982), all-wave model, for a sensitivity only.
LOW = 0.985
# Two isolated extreme observations. The baseline 0 °C comparison uses
# neither skin nor an outlier test. Repeat the skin check retaining both.
COLD_FLAGS = pd.to_datetime(["1996-01-04 10:00", "1996-02-16 16:00"])


def save(name, rows):
    pd.DataFrame(rows).to_csv(ROOT / (name + ".csv"), float_format="%.10g", index=False)


def samples(x):
    snow = x.depth.gt(0)
    dry = snow & x.dry
    return {
        "snow": snow,
        "dry": dry,
        "day": dry & x.sw.gt(20),  # observation screen from Morin et al. (2012)
        "dim": dry & x.sw.between(0, 20, inclusive="right"),
        "night": dry & x.sw.eq(0),
        "rain": snow & x.rain.gt(0),
        "cold": dry & x.profile.eq("cold"),
        "ripe": dry & x.profile.eq("near"),
        "winter": snow & x.index.month.isin([12, 1, 2]),
        "spring": snow & x.index.month.isin([3, 4, 5]),
        "dry_overcast": dry & x.cloud.eq(1),
        "dry_other": dry & x.cloud.lt(1),
        "dry_cold_release": dry
        & x.profile.eq("cold")
        & x.bulk_out.ge(0.4)
        & x.q1.notna()
        & x.q5.notna(),
    }


def reference(x):
    # Sign convention positive into snow. No prescribed albedo in a gap.
    x = x.copy()
    x["solar"] = F * 25.4 * 0.0607 * x.rad * (1 - x.alpha) / 0.5
    x["alpha_obs"] = x.albedo.where(x.depth.gt(0))
    x["incoming"] = x.sw
    x["absorbed"] = ((1 - x.alpha_obs) * x.sw).mask(x.sw.eq(0), 0.0)
    x["solar_lo"] = x.solar - x.absorbed.fillna(x.sw)
    x["solar_hi"] = x.solar - x.absorbed.fillna(0.0)
    x["lw_emp"] = B * x.air - CLEAR * (1 - x.cloud)
    x["lw_ref"] = x.lw - BLACK
    x["lw_err"] = x.lw_emp - x.lw_ref
    x["wind0"] = F * x.q0 - x.solar - x.lw_emp
    # Reconstruct the split independently including the calm-wind branch.
    speed = x.wind * 3600 / 1609
    wind = (
        F
        * 25.4
        / 24
        * 1.8
        * np.where(
            speed > 0,
            0.0084 * speed * (0.22 * x.air + 0.78 * x.dew) * 1.57 * 10 ** (-1 / 6),
            0.045 * x.air,
        )
    )
    np.testing.assert_allclose(x.wind0, wind, atol=0.0003, rtol=1e-5)
    x["rain_w"] = F * x.rain_heat
    x["skin_ok"] = x.skin.le(0) & ~x.index.isin(COLD_FLAGS)
    # Stress the reference fluxes by the field study's approximate uncertainty.
    # The empirical forcing stays fixed. Preserve 0 <= reflected <= incoming.
    x["sw_stress_low"] = x.solar - x.sw * (1.1 - 0.9 * x.alpha_obs.fillna(0))
    x["sw_stress_high"] = x.solar - x.sw * (0.9 - 1.1 * x.alpha_obs.fillna(1)).clip(
        lower=0
    )
    return x


def exchange(x):
    """Reconstruct duration, integral of T and integral of (273.15+T)^4.
    No change to input states. Time in hours, T in Celsius.
    """
    mass = opening(x, x.bulk_swe)
    u = mass + x.snow
    mix = (
        C
        * (
            mass * opening(x, x.bulk_temp)
            + x.snow * x.air.astype("f4").astype(float).clip(upper=0)
        )
        + x.rain_heat
    )
    active = (u > 0) & (mix < u)
    # Positive unused heat is potential supply after the last ice melts.
    duration = (1 - x.bulk_unused / x.q0.where(x.q0 > 0, 1)).where(active, 0.0)
    cold = x.bulk_cold_h
    assert (
        (duration >= 0).all()
        and (duration <= 1).all()
        and (duration >= cold - 1e-12).all()
    )
    # In each cold segment all rain has frozen. T(t)=E+(Tinit-E) exp(-t/tau).
    cap = C * (u + x.rain)
    equilibrium = x.q0 / x.k
    initial = (mix + x.rain).clip(upper=0) / cap.where(cap > 0, 1.0)
    tau = cap / x.k
    t = np.zeros(len(x))
    fourth = (duration - cold) * FREEZE**4
    for j in range(5):
        weight = (
            cold if j == 0 else -tau * np.expm1(-j * cold / tau.where(tau > 0, 1)) / j
        )
        moment = weight * (initial - equilibrium) ** j
        if j <= 1:
            t = t + equilibrium ** (1 - j) * moment
        fourth = fourth + math.comb(4, j) * (FREEZE + equilibrium) ** (4 - j) * moment
    np.testing.assert_allclose(
        duration * x.q0 - x.k * t, x.bulk_heat, atol=1e-11, rtol=0.0
    )
    assert (t <= 1e-10).all()
    return duration, t, fourth


def ledger(x):
    h, t, fourth = exchange(x)
    x["h"] = h
    x["degree_h"] = t
    # W/m² integrated for part or all of an hour, then mm melt equivalent.
    x["s_in"] = h * x.solar / F
    x["l_in"] = (h * x.lw_emp - B * t) / F
    x["wind_in"] = (x.wind0 * h - (F * x.k - B) * t) / F
    np.testing.assert_allclose(
        x.s_in + x.l_in + x.wind_in, x.bulk_heat, atol=1e-11, rtol=0
    )
    x["sw_low"] = h * x.solar_lo / F
    x["sw_high"] = h * x.solar_hi / F
    # Evaluate station LW at the model's instantaneous temperature.
    x["lw_station"] = (h * x.lw - SIGMA * fourth) / F
    x["lw_gap"] = x.l_in - x.lw_station
    other = x.l_in - LOW * x.lw_station
    x["low"] = x.sw_low + np.minimum(other, x.lw_gap)
    x["high"] = x.sw_high + np.maximum(other, x.lw_gap)
    lo = x.lw_station - 0.10 * x.lw * h / F
    hi = x.lw_station + 0.10 * x.lw * h / F
    x["stress_lower"] = x.sw_stress_low * h / F + x.l_in - np.maximum(hi, LOW * hi)
    x["stress_upper"] = x.sw_stress_high * h / F + x.l_in - np.minimum(lo, LOW * lo)
    x["ice0"] = opening(x, x.bulk_swe)
    x["cold_stock"] = C * x.bulk_swe * x.bulk_temp
    x["snow_heat"] = C * x.snow * x.air.astype("f4").astype(float).clip(upper=0)
    return x


def rms(v):
    return np.sqrt((v**2).mean())


def metrics(a):
    # Compare the daily proxy with the longwave flux implied by a 0 °C surface.
    # Decompose MSE without fitting any cloud coefficient.
    e = a.lw_err
    by_day = e.groupby(a.index.normalize()).transform("mean")
    required = a.lw_ref - B * a.air
    outside = required - required.clip(-CLEAR, 0.0)
    low = np.minimum(e, a.lw_emp - LOW * a.lw_ref)
    high = np.maximum(e, a.lw_emp - LOW * a.lw_ref)
    w = a[a.absorbed.notna()]
    gap = w.solar - w.absorbed
    largest = e.abs().idxmax()
    lo = a.lw_ref - 0.10 * a.lw
    hi = a.lw_ref + 0.10 * a.lw
    stress_low = a.lw_emp - np.maximum(hi, LOW * hi)
    stress_high = a.lw_emp - np.minimum(lo, LOW * lo)
    return {
        "stress_lw_lo": stress_low.mean(),
        "stress_lw_hi": stress_high.mean(),
        "stress_rad_lo": (stress_low + a.sw_stress_low).mean(),
        "stress_rad_hi": (stress_high + a.sw_stress_high).mean(),
        "hours": len(a),
        "seasons": a.season.nunique(),
        "sw_known": len(w),
        "incident": a.sw.mean(),
        "sw_model": a.solar.mean(),
        "known_solar": w.solar.mean(),
        "known_absorbed": w.absorbed.mean(),
        "known_sw_bias": gap.mean(),
        "sw_min": a.solar_lo.mean(),
        "sw_max": a.solar_hi.mean(),
        "lw_down": a.lw.mean(),
        "lw_model": a.lw_emp.mean(),
        "lw_ref": a.lw_ref.mean(),
        "lw_bias": e.mean(),
        "lw_bias_low_eps": (a.lw_emp - LOW * a.lw_ref).mean(),
        "lw_mae": e.abs().mean(),
        "lw_rmse": rms(e),
        "daily_rms": rms(by_day),
        "within_rms": rms(e - by_day),
        "outside": (outside != 0).sum(),
        "outside_rms": rms(outside),
        "sunmap": a.cloud.mean(),
        "saturated": a.cloud.eq(1).sum(),
        "positive": (e > 0).sum(),
        "rad_min": (low + a.solar_lo).mean(),
        "rad_max": (high + a.solar_hi).mean(),
        "wind": a.wind0.mean(),
        "rain": a.rain_w.mean(),
        "max_at": largest,
        "max_model": a.lw_emp[largest],
        "max_reference": a.lw_ref[largest],
    }


def skin_tests(a):
    # The archive reports brightness temperature assuming emissivity one.
    # Infer the kinetic temperature that would give the same upward flux
    # with partial reflection of downwelling LW. No double correction.
    b = a.skin.dropna()
    up = SIGMA * (FREEZE + b) ** 4
    for method, temp in [
        ("strict", a.skin.where(a.skin_ok)),
        ("retain_cold", a.skin.where(a.skin <= 0)),
        ("clip_positive", a.skin.clip(upper=0).mask(a.index.isin(COLD_FLAGS))),
        ("reported", a.skin),
        ("epsilon985", ((up - (1 - LOW) * a.lw) / (LOW * SIGMA)) ** 0.25 - FREEZE),
    ]:
        if method == "epsilon985":
            temp = temp.where(a.skin_ok & temp.le(0))
        temp = temp.dropna()
        g = a.loc[temp.index]
        empirical = g.lw_emp - B * temp
        benchmark = (
            g.lw - up.reindex(g.index)
            if method == "epsilon985"
            else g.lw - SIGMA * (temp + FREEZE) ** 4
        )
        diff = empirical - benchmark
        yield {
            "method": method,
            "n": len(temp),
            "missing": a.skin.isna().sum(),
            "positive_skin": a.skin.gt(0).sum(),
            "cold_flag": a.index.isin(COLD_FLAGS).sum(),
            "temperature": temp.mean(),
            "lw_model": empirical.mean(),
            "lw_reference": benchmark.mean(),
            "bias": diff.mean(),
            "mae": diff.abs().mean(),
            "same_hours_at_zero": g.lw_err.mean(),
        }


def integrals(a):
    return {
        "hours": len(a),
        "exchange_h": a.h.sum(),
        "stress_low": a.stress_lower.sum(),
        "stress_high": a.stress_upper.sum(),
        "sw_in": a.s_in.sum(),
        "lw_in": a.l_in.sum(),
        "wind_in": a.wind_in.sum(),
        "rain_heat": a.rain_heat.sum(),
        "sw_min": a.sw_low.sum(),
        "sw_max": a.sw_high.sum(),
        "lw_ref": a.lw_station.sum(),
        "lw_gap": a.lw_gap.sum(),
        "min_gap": a.low.sum(),
        "max_gap": a.high.sum(),
        "out": a.bulk_out.sum(),
        "melt": a.bulk_melt.sum(),
        "freeze": a.bulk_freeze.sum(),
    }


def pits(x, case):
    # Same interval convention as ../col_de_porte/compare.py.
    for yr, a in x.groupby("season"):
        for start, end in itertools.pairwise(a.manual.dropna().index):
            v = a.loc[start:end].iloc[1:]
            entering = a.loc[start]
            closing = a.loc[end]
            drift = (entering.bulk_swe - entering.manual) - (
                closing.bulk_swe - closing.manual
            )
            lost = entering.manual + v.p.sum() - closing.manual
            sensible = closing.cold_stock - entering.cold_stock
            terms = v.bulk_heat + v.snow_heat + v.rain_heat - v.bulk_excess
            np.testing.assert_allclose(
                terms.sum() - sensible + v.rain.sum(),
                v.bulk_out.sum(),
                atol=1e-9,
                rtol=0,
            )
            yield dict(
                case=case,
                season=yr,
                start=start,
                end=end,
                obs_open=entering.manual,
                obs_end=closing.manual,
                sim_open=entering.bulk_swe,
                sim_end=closing.bulk_swe,
                snow=v.snow.sum(),
                rain=v.rain.sum(),
                inferred=lost,
                q1=v.q1.sum(min_count=len(v)),
                q5=v.q5.sum(min_count=len(v)),
                drift=drift,
                all_snow=entering.depth > 0 and v.depth.gt(0).all(),
                continuous_ice=v.ice0.gt(0).all() and closing.bulk_swe > 0,
                fresh_heat=v.snow_heat.sum(),
                d_cold=sensible,
                excess=v.bulk_excess.sum(),
                **integrals(v),
            )


def storms(x, case):
    # A previous calendar day is a proxy for an opening stock. Never use
    # the storm day's daily mean as an antecedent measurement.
    ev = pd.read_csv(REPLAY / "events.csv", parse_dates=["start"])
    t = ev[(ev.case == case) & ev.source.isin(["bulk", "q1", "q5"])]
    stock = x.groupby(x.index.normalize()).agg(
        measured=("counter", "first"), simulated=("bulk_swe", "mean")
    )
    for start, g in t.groupby("start"):
        prior = stock.loc[start.normalize() - pd.Timedelta(days=1)]
        if not prior.measured > 0:
            continue
        row = {
            "case": case,
            "start": start,
            "prior_counter": prior.measured,
            "prior_model": prior.simulated,
            "relative_error": abs(prior.simulated / prior.measured - 1),
        }
        for e in g.itertuples():
            for key in ("peak", "volume", "tail", "centroid", "first_hour", "ongoing"):
                row[e.source + "_" + key] = getattr(e, key)
            if e.source == "bulk":
                row["opening_swe"] = e.opening_swe
        yield row


def interval_counts(intervals):
    # Continuous measured snow and positive modeled ice at every boundary.
    rows = []
    for case, tab in intervals.groupby("case"):
        continuous = tab[tab.all_snow & tab.continuous_ice]
        for group, t in [
            ("all", tab),
            ("continuous", continuous),
            ("nonnegative", continuous[continuous.inferred >= 0]),
            (
                "shared",
                continuous[
                    continuous.start.isin(
                        intervals.groupby("start")
                        .continuous_ice.all()
                        .loc[lambda v: v]
                        .index
                    )
                ],
            ),
        ]:
            for ref in ["inferred", "q5", "q1"]:
                v = t[t[ref].notna()]
                error = v.out - v[ref]
                more = error[error > 0]
                a = v.loc[more.index]
                rows.append(
                    {
                        "case": case,
                        "group": group,
                        "ref": ref,
                        "intervals": len(v),
                        "higher": len(a),
                        "median_excess": more.median(),
                        "median_lw": a.lw_gap.median(),
                        "median_low": a.min_gap.median(),
                        "median_high": a.max_gap.median(),
                        "lw_sufficient": a.lw_gap.ge(more).sum(),
                        "low_sufficient": a.min_gap.ge(more).sum(),
                        "high_insufficient": a.max_gap.lt(more).sum(),
                        "stress_sufficient": a.stress_low.ge(more).sum(),
                        "stress_insufficient": a.stress_high.lt(more).sum(),
                    }
                )
    save("counts", rows)


def uncertainty(annual):
    rows = []
    rng = np.random.default_rng(20261226)
    for (case, name), g in annual.groupby(["case", "sample"]):
        take = rng.integers(len(g), size=(10000, len(g)))
        weight = g.hours.to_numpy()[take]
        for col in ["lw_bias", "sw_min", "sw_max", "rad_min", "rad_max"]:
            a = g[col].to_numpy()
            low, high = np.quantile(
                np.average(a[take], axis=1, weights=weight), [0.025, 0.975]
            )
            rows.append(
                {
                    "case": case,
                    "sample": name,
                    "term": col,
                    "winters": len(g),
                    "positive": (a > 0).sum(),
                    "min_year": a.min(),
                    "max_year": a.max(),
                    "lower": low,
                    "upper": high,
                }
            )
    save("uncertainty", rows)


def main(folder, work):
    work.mkdir(exist_ok=True)
    tabs = {k: [] for k in ["flux", "skin", "winters", "energy", "intervals", "storms"]}
    for case in CASES:
        x = ledger(reference(pd.read_parquet(folder / (case + ".parquet"))))
        if case == "hourly":
            masks = samples(
                x
            )  # Hold the primary release screen fixed for both histories.
        for name, mask in masks.items():
            a = x[mask]
            key = {"case": case, "sample": name}
            tabs["energy"].append({**key, **integrals(a)})
            tabs["flux"].append({**key, **metrics(a)})
            if case == "hourly":
                tabs["skin"].extend(dict(sample=name, **row) for row in skin_tests(a))
            for yr, v in a.groupby("season"):
                tabs["winters"].append({**key, "season": yr, **metrics(v)})
        tabs["intervals"].extend(pits(x, case))
        tabs["storms"].extend(storms(x, case))
        x.to_parquet(work / (case + ".parquet"))
    interval_counts(pd.DataFrame(tabs["intervals"]))
    uncertainty(pd.DataFrame(tabs["winters"]))
    for name, rows in tabs.items():
        save(name, rows)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
