"""Dry-spell accounting, forcing substitutions and a signed, causal exposure diagnostic."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from energy import CP, LF, integrate
from melt_trace import HERE, KEY, SITES, spells, terms

# isort: split
from summarize import Intervals

DAY = [*KEY, "day"]
PARTS = ["solar", "thermal", "cloud_loss", "forced", "sheltered"]
SCENARIOS = [
    "feedback",
    "air_only",
    "station_feedback",
    "release",
    "embedded",
    "pore",
    "rst",
    "open_gate",
    "h4_only",
    "day_net",
    "carry_gate",
    "carry_zero",
    "carry",
    "initial_only",
    "station",
    "start_air",
    "station_gate",
    "station_carry",
]


def carry(x, energy, initial):
    # On one dry spell, debt is repaid before further positive release.
    # Equivalently cumulative delivery is the running high of cumulative
    # signed supply above the initial debt, capped by opening ice.
    key = [x[k] for k in KEY]
    cumulative = energy.groupby(key).cumsum() - initial
    high = cumulative.clip(lower=0).groupby(key).cummax()
    released = np.minimum(high, x.opening)
    debt = high - cumulative
    step = released - released.groupby(key).shift(fill_value=0.0)
    assert (step.dropna() >= 0).all()
    return step, debt


def observed(x):
    obs = pd.read_csv(HERE / "hourly.csv.gz", parse_dates=["time"]).sort_values(
        [*KEY, "time"]
    )
    g = obs.groupby(KEY)
    obs["station_c"] = (obs.TOBS - 32) / 1.8
    obs["prior_c"] = g.station_c.shift()
    obs["wteq"] = 25.4 * obs.WTEQ
    obs["wteq0"] = g.wteq.shift()
    obs["v_swe"] = obs.WTEQ_qc.eq("V") & g.WTEQ_qc.shift().eq("V")
    merged = x.merge(obs, on=[*KEY, "time"], how="left", validate="1:1", indicator=True)
    assert merged.pop("_merge").eq("both").all()
    first = merged[merged.hour == 1]
    last = merged[merged.hour == 24]
    np.testing.assert_allclose(last.obs_swe, last.wteq, rtol=1e-13)
    np.testing.assert_allclose(first.obs_open, first.wteq0, rtol=1e-13)
    return merged


def experiments(work, standard=False):
    suffix = "-standard" if standard else ""
    x = observed(
        pd.concat(
            [pd.read_parquet(work / f"{s}{suffix}.parquet") for s in SITES],
            ignore_index=True,
        )
    )
    g = x.groupby(KEY, sort=False)
    x["opening"] = g.s0.transform("first")
    x["debt0"] = -CP / LF * g.ice_c.transform("first") * x.opening
    x["open_gate"] = x.signed.clip(lower=0)
    x["enabled"] = x.signed.where(x.gate, 0.0)
    x["ignored"] = (-x.enabled).clip(lower=0)
    x["blocked"] = x.open_gate.where(~x.gate, 0.0)
    x["cold_melt"] = x.release.where(x.pre_c < 0, 0.0)
    x["h4_only"] = terms(x, x.temp, x.h4).sum(axis=1).clip(lower=0).where(x.gate, 0.0)
    # Gated daily net is a retrospective comparator, never an hourly driver.
    net = x.groupby(DAY).enabled.transform("sum").clip(lower=0)
    x["day_net"] = net.where(x.hour == 24, 0.0)
    for k, signed, init in [
        ("carry", x.signed, x.debt0),
        ("carry_gate", x.enabled, x.debt0),
        ("carry_zero", x.signed, 0.0),
        ("initial_only", x.open_gate, x.debt0),
    ]:
        x[k], debt = carry(x, signed, init)
        if k == "carry":
            x["debt"] = debt
            remaining = x.opening - x.groupby(KEY)[k].cumsum()
            x["implied_c"] = -debt * LF / CP / remaining.where(remaining > 0)
    # Aggregates of substituted hours only appear for fully observed spells.
    high_low = (x.obs_high + x.obs_low) / 2
    for k, temp in [("station", x.station_c), ("start_air", x.prior_c)]:
        signed = terms(x, temp, x.dew).sum(axis=1, skipna=False)
        x[k] = signed.clip(lower=0).where(x.gate, 0.0).where(temp.notna())
        if k == "station":
            x["station_signed"] = signed
            x["station_gate"] = (
                signed.clip(lower=0)
                .where(high_low >= 0, 0.0)
                .where(high_low.notna() & temp.notna())
            )
            x["station_carry"], _ = carry(x, signed, x.debt0)
            x.loc[
                g.station_c.transform("count") != g.hour.transform("size"),
                "station_carry",
            ] = np.nan
    # All alternate snow-release schedules respect the initial ice supply.
    for k in [
        "open_gate",
        "h4_only",
        "day_net",
        "station",
        "start_air",
        "station_gate",
    ]:
        total = g[k].cumsum().clip(upper=x.opening)
        x[k] = total - total.groupby([x[key] for key in KEY]).shift(fill_value=0)
    integrate(x)
    x["feedback_swe"] = x.opening - g.feedback.cumsum()
    x["air_diff"] = x.temp - x.station_c
    x["obs_hour_loss"] = x.wteq0 - x.wteq
    for k in PARTS:
        x[k + "_active"] = x[k].where(x.release > 0, 0.0)
    return x


def daily(x):
    g = x.groupby(DAY, sort=False)
    z = g.first()[
        [
            "year",
            "number",
            "s0",
            "obs_open",
            "obs_swe",
            "obs_loss",
            "strict",
            "avg",
            "gate",
            "ice_c",
        ]
    ]
    z["s1"] = g.s1.last()
    z["obs_air_hours"] = g.station_c.count()
    z["obs_swe_hours"] = g.wteq.count()
    z["temp_bias"] = g.air_diff.mean()
    z["cold_hours"] = g.pre_c.agg(lambda d: (d < 0).sum())
    z["end_c"] = g.end_c.last()
    z["feedback_c"] = g.feedback_c.last()
    for k in [
        "signed",
        "release",
        "feedback",
        "air_only",
        "blocked",
        "ignored",
        "cold_melt",
        "carry",
        "carry_zero",
        "day_net",
        *[v + "_active" for v in PARTS],
    ]:
        z[k] = g[k].sum()
    z["error"] = z.release - z.obs_loss
    return z.reset_index()


def aggregate(x, d):
    g = x.groupby(KEY, sort=False)
    z = g.first()[
        ["year", "cold", "within", "opening", "ice_c", "debt0", "obs_open", "day"]
    ].rename(columns={"day": "first"})
    z["end"] = g.day.last()
    z["hours"] = g.size()
    z["mean_air_bias"] = g.air_diff.mean()
    z["air_hours"] = g.station_c.count()
    z["swe_hours"] = g.wteq.count()
    z["strict"] = g.strict.all()
    z["verified_hourly"] = g.v_swe.all()
    z["min_feedback_c"] = g.feedback_c.min()
    z["min_implied_c"] = g.implied_c.min()
    z["obs_loss"] = d.groupby(KEY).obs_loss.sum()
    z["gate_hours"] = g.gate.sum()
    for k in [
        "signed",
        "blocked",
        "ignored",
        "cold_melt",
        *[v + "_active" for v in PARTS],
        *[k for k in SCENARIOS if k not in ["embedded", "rst", "pore"]],
    ]:
        z[k] = g[k].sum().where(g[k].count() == z.hours)
    # Independent check via a forward hourly update, including nights.
    for key, part in g:
        ice = part.s0.iloc[0]
        debt = z.at[key, "debt0"]
        for q in part.signed:
            ice = max(0.0, ice - max(q - debt, 0.0))
            debt = max(0.0, debt - q)
        np.testing.assert_allclose(
            ice, z.at[key, "opening"] - z.at[key, "carry"], atol=1e-10, rtol=1e-12
        )
    events = spells().set_index(KEY).loc[z.index]
    np.testing.assert_allclose(
        events.creep_swe_gain - events.creep_swe_end, z.release, atol=0.00025
    )
    np.testing.assert_allclose(
        events.obs_swe_gain - events.obs_swe_end, z.obs_loss, atol=1e-9
    )
    controls = pd.read_csv(HERE / "controls.csv").query("mode=='D'").set_index(KEY)
    for k, case, arm in [
        ("embedded", "hp-embedded", "zero"),
        ("pore", "hp-daily", "pore"),
        ("rst", "rst-daily", "zero"),
    ]:
        z[k] = controls[(controls.case == case) & (controls.arm == arm)].release
    z["error"] = z.release - z.obs_loss
    z["at_or_below"] = z.opening <= z.obs_open
    return z.reset_index()


def summaries(z):
    ci = Intervals(z)
    complete = z[["station", "station_gate", "start_air"]].notna().all(axis=1)
    screens = [
        ("all", z),
        ("cold_gauge", z[z.cold & z.within]),
        ("strict", z[z.strict]),
        ("verified_hourly", z[z.verified_hourly]),
        ("common_air", z[complete]),
        ("at_or_below", z[z.at_or_below]),
        ("other_years", z[z.year != 2022]),
    ]
    screens.extend((str(s), t) for s, t in z.groupby("site"))
    for name, block in screens:
        for k in SCENARIOS:
            q = block.dropna(subset=[k])
            err = q[k] - q.obs_loss
            delta = err.abs() - q.error.abs()
            low, high = ci.estimate(err, q.year)
            lo, hi = ci.estimate(delta, q.year)
            yield {
                "group": name,
                "test": k,
                "n": len(q),
                "years": q.year.nunique(),
                "observed": q.obs_loss.mean(),
                "baseline": q.release.mean(),
                "value": q[k].mean(),
                "bias": err.mean(),
                "bias_lo": low,
                "bias_hi": high,
                "mae": err.abs().mean(),
                "delta_mae": delta.mean(),
                "low": lo,
                "high": hi,
                "better": (delta < 0).sum(),
                "worse": (delta > 0).sum(),
            }


def clock(x):
    # Keep signed pillow changes, including gains. Compare the same observed hours.
    for (site, hour), t in x.groupby(["site", "hour"]):
        paired = t.dropna(subset=["obs_hour_loss"])
        yield {
            "site": site,
            "hour": hour,
            "n": len(t),
            "paired": len(paired),
            "obs_loss": paired.obs_hour_loss.mean(),
            "release": paired.release.mean(),
            "feedback": paired.feedback.mean(),
            "air_n": t.air_diff.count(),
            "air_bias": t.air_diff.mean(),
            "air_mae": abs(t.air_diff).mean(),
            "cold_melt": paired.cold_melt.mean(),
        }


def monthly(d):
    ci = Intervals(d)
    for month, t in d.groupby(d.day.dt.month):
        for k in ["release", "feedback", "air_only", "carry", "day_net"]:
            error = t[k] - t.obs_loss
            low, high = ci.estimate(error, t.year)
            yield {
                "month": month,
                "test": k,
                "days": len(t),
                "years": t.year.nunique(),
                "observed": t.obs_loss.mean(),
                "value": t[k].mean(),
                "bias": error.mean(),
                "mae": error.abs().mean(),
                "low": low,
                "high": high,
            }


if __name__ == "__main__":
    work = Path(sys.argv[1])
    x = experiments(work)
    d = daily(x)
    z = aggregate(x, d)
    x.to_parquet(work / "hours.parquet", index=False)
    for name, rows in [
        ("events", z),
        ("days", d),
        ("months", monthly(d)),
        ("summary", summaries(z)),
        ("timing", clock(x)),
    ]:
        pd.DataFrame(rows).to_csv(
            HERE / (name + ".csv"), index=False, float_format="%.10g"
        )
