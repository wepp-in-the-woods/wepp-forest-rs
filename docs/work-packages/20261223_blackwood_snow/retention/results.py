"""Common comparisons, conditional year bootstrap and event records."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from analyze import ENERGY
from replay import FIELDS, HERE, KEYS, SITES, observations, stream


def save(name, t):
    t.to_csv(HERE / (name + ".csv"), index=False, float_format="%.10g")


def blocks(t, keys, columns):
    g = t.groupby(keys)
    return g[columns].mean().assign(days=g.size()).reset_index()


def dry_results(work, d):
    d["abs_error"] = abs(d.rm - d.loss)
    d["unreleased"] = d["melt"] - d.rm
    d["shrinking_silent"] = (d.rm == 0) & (d.depth < d.d0)
    d["month"] = d.day.dt.month
    d["year"] = d.day.dt.year
    d["start"] = d.spell == d.day
    d["cold"] = d.avg < 0
    d["dense_observed"] = (
        (d.obs0 / d.obs_d0.where(d.obs_d0 > 0) > 350)
        .where(d.obs_d0 > 0, np.nan)
        .astype(float)
    )
    cols = [
        "loss",
        "rm",
        "abs_error",
        "melt",
        "unreleased",
        "rho0",
        "s0",
        "cold",
        "blocked",
        "potential",
        "h4_potential",
        "dense_observed",
    ] + ENERGY
    keys = ["mode", "case", "trial"]
    save("dry", blocks(d, keys, cols))
    save("months", blocks(d, keys + ["month"], cols))
    save("stations", blocks(d, keys + ["site"], cols))
    save("quality", blocks(d[d.verified], keys, cols))
    save(
        "loss_days",
        blocks(
            d[(d.trial == "continuous") & (d.loss > 0)],
            keys,
            ["loss", "rm", "shrinking_silent"],
        ),
    )
    g = d.groupby(keys + ["site", "spell"])
    events = g.agg(
        days=("day", "size"),
        closing=("day", "last"),
        opening_swe=("s0", "first"),
        opening_depth=("d0", "first"),
        opening_density=("rho0", "first"),
        end_swe=("s", "last"),
        end_depth=("depth", "last"),
        end_density=("rho", "last"),
        obs_open=("obs0", "first"),
        obs_close=("obs", "last"),
        obs_loss=("loss", "sum"),
        applied=("melt", "sum"),
        release=("rm", "sum"),
    ).reset_index()
    assert (
        events.spell + pd.to_timedelta(events.days - 1, unit="D") == events.closing
    ).all()
    events["error"] = events.release - events.obs_loss
    save(
        "spells",
        events.groupby(keys)
        .agg(
            n=("days", "size"),
            mean_bias=("error", "mean"),
            mae=("error", lambda x: abs(x).mean()),
            zero_release=("release", lambda x: sum(x == 0)),
        )
        .reset_index(),
    )
    ward = (events.site == 848) & (events.spell == "2022-04-23")
    save("ward", events[ward])
    # A portable series for the viewer. Do not sum WAT display values.
    z = d[d["mode"] == "D"].sort_values(["site", "day", "case", "trial"])
    z.to_parquet(work / "series.parquet", index=False)
    # Resample complete springs, preserving cross-station and paired correlations.
    draws = np.random.default_rng(20261225).integers(0, 43, size=(10000, 43))

    def interval(x):
        g = x.groupby("year")
        totals = g[["loss", "rm"]].sum().reindex(range(1983, 2026), fill_value=0)
        assert list(totals.index) == list(range(1983, 2026))
        a = (totals.rm - totals.loss).to_numpy()
        n = g.size().reindex(totals.index, fill_value=0).to_numpy()
        low, high = np.quantile(
            a[draws].sum(axis=1) / n[draws].sum(axis=1), [0.025, 0.975]
        )
        return pd.Series({"bias": a.sum() / n.sum(), "low": low, "high": high})

    samples = []
    for period, x in [("all", z), *list(z.groupby("month"))]:
        samples.append(
            x.groupby(["case", "trial"])
            .apply(interval)
            .reset_index()
            .assign(month=period)
        )
    save("intervals", pd.concat(samples))
    # Inferred density is a ratio of two sensors, restricted to positive depth.
    v = z[(z.trial == "continuous") & (z.case == "rst-daily") & (z.obs_d0 > 0)].copy()
    v["observed_ratio"] = v.obs0 / v.obs_d0
    save(
        "ratios",
        v.groupby(["site", "month"])
        .agg(
            days=("day", "size"),
            median_kg_m3=("observed_ratio", "median"),
            above350=("dense_observed", "mean"),
        )
        .reset_index(),
    )


def wet_results(w):
    keys = ["mode", "case", "trial"]
    cols = [
        "s0",
        "rho0",
        "p",
        "snow",
        "rain",
        "held",
        "melt",
        "drain",
        "rm",
        "reset",
        "gain",
        "obs_p",
        "obs_gain",
    ]
    w["gain"] = w.s - w.s0
    for site in SITES.index:
        obs = observations(site)
        idx = w.site == site
        w.loc[idx, "obs_p"] = w.day[idx].map(obs.obs_p)
        w.loc[idx, "obs_gain"] = w.day[idx].map(obs.obs_swe.diff())
    w["month"] = w.day.dt.month
    save("wet", blocks(w[w.month.isin([3, 4, 5])], keys, cols))
    save("wet_months", blocks(w, keys + ["month"], cols))
    examples = []
    for left, right in [
        ("1996-12-29", "1997-01-01"),
        ("2005-12-30", "2006-01-01"),
        ("2017-01-08", "2017-01-09"),
        ("2018-04-06", "2018-04-08"),
        ("2022-04-11", "2022-04-22"),
    ]:
        examples.append(w[w.day.between(left, right)])
    save(
        "storms",
        pd.concat(examples)[["site", "day"] + keys + cols].sort_values(
            ["site", "day"] + keys
        ),
    )


def paired(dry, wet):
    # Preserve both operands at the largest mismatch and the sums over
    # exactly the same scored days. Wet restarts are one-day experiments.
    rows = []
    for window, table in [("dry", dry), ("wet", wet)]:
        for keys, x in table.groupby(["site", "case", "trial"]):
            pair = x.pivot(index="day", columns="mode", values="rm")
            assert pair.notna().all().all()
            diff = (pair.D - pair.S).abs()
            when = diff.idxmax()
            row = {
                "window": window,
                "site": keys[0],
                "case": keys[1],
                "trial": keys[2],
                "days": len(x) // 2,
                "date": when,
                "max_mm": diff.max(),
                "D_sum_mm": pair.D.sum(),
                "S_sum_mm": pair.S.sum(),
            }
            for _, v in x[x.day == when].iterrows():
                for key in ["s0", "rho0", "p", "melt", "rm"]:
                    row[v["mode"] + "_" + key] = v[key]
            rows.append(row)
    save("paired", pd.DataFrame(rows))


def hourly(work):
    rows = []
    for case in KEYS:
        z = stream(work / "848" / ("D-" + case))
        x = z[(z[:, 0, 0] >= 2022113) & (z[:, 0, 0] <= 2022122) & (z[:, 0, 1] == 0)]
        a = pd.DataFrame(x.reshape(-1, len(FIELDS)), columns=FIELDS)
        assert len(a) == 240
        rows.append(a.assign(case=case))
    save("ward_hours", pd.concat(rows))


if __name__ == "__main__":
    work = Path(sys.argv[1])
    dry = pd.read_parquet(work / "dry.parquet")
    wet = pd.read_parquet(work / "wet.parquet")
    paired(dry, wet)
    dry_results(work, dry)
    wet_results(wet)
    hourly(work)
    for k in ["audit", "brackets"]:
        save(k, pd.read_parquet(work / (k + ".parquet")))
