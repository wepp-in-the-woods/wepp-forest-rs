"""Score the frozen comparison. Keep failed distributed runs out of paired means."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from collect import HERE, RUNS, save

CASES = ["legacy", "phase", "pack", "both"]
KEYS = ["group", "weather", "mode"]
METRICS = [
    "swe",
    "depth",
    "bias",
    "depth_bias",
    "earlier",
    "later",
    "depth_earlier",
    "depth_later",
    "april_error",
    "april_bias",
    "peak_error",
    "peak_bias",
    "peak_lag",
    "peak_days",
    "out_lag",
    "out_days",
    "density_error",
    "density_bias",
    "volume",
    "mass",
    "cold",
    "dry",
    "warm",
]


def timing(s):
    if s.isna().any() or s.max() <= 0:
        return np.nan, pd.NaT, pd.NaT
    peak = s.idxmax()
    zero = s.loc[peak:].eq(0)
    return s.max(), peak, zero.idxmax() if zero.any() else pd.NaT


def inputs(x, z):
    gauge = x.precip.notna()
    winter = x.index.month.isin([11, 12, 1, 2, 3, 4])
    wet = x.pr > 0
    return {
        "gauge_days": gauge.sum(),
        "negative": x.precip.lt(0).sum(),
        "gauge_mm": x.precip.sum(),
        "climate_mm": x.pr[gauge].sum(),
        "wet_days": wet.sum(),
        "duration_h": x.duration[wet].mean(),
        "dew_gt_min": (x.dew > x.tmin).sum(),
        "dew_eq_min": (x.dew == x.tmin).sum(),
        "mean_dew_winter": x.dew[winter].mean(),
        "min_n": x.low[winter].count(),
        "max_n": x.high[winter].count(),
        "low_bias": (x.tmin - x.low)[winter].mean(),
        "high_bias": (x.tmax - x.high)[winter].mean(),
        "mean_cover": z.cover.mean(),
        "no_frost_module": z.front.lt(0).sum(),
    }


def evaluate(work):
    rows, forcing, soil = [], [], []
    frozen = pd.read_csv(HERE / "masks.csv").set_index(["id", "wy"])
    for (site, weather, mode), runs in RUNS.groupby(
        ["id", "weather", "mode"], sort=False
    ):
        r = runs.iloc[0]
        folder = work / str(site)
        key = {"id": site, "group": r.group, "weather": weather, "mode": mode}
        frame = pd.read_parquet(folder / (weather + ".parquet"))
        x = frame.loc[r["from"] : r.to]
        sims = {
            j.case: pd.read_parquet(folder / (j.key + ".parquet")).loc[x.index]
            for j in runs.itertuples()
            if (folder / j.key / "interchange/H.wat.parquet").exists()
        }
        if not sims:
            continue
        common = x.swe.gt(0) & x.depth.gt(0) & (len(sims) == 4)
        for z in sims.values():
            common &= z.swe.gt(0) & z.depth.gt(0)
        density = (x.swe / x.depth).where(common)
        prev = x.swe.shift()
        masks = {
            "cold": x.pr.gt(0) & x.tmax.le(0),
            "dry": x.pr.eq(0) & prev.gt(0),
            "warm": x.pr.gt(0) & x.tmin.gt(0) & prev.gt(0),
        }
        for case, z in sims.items():
            ids = dict(**key, case=case, paired=len(sims) == 4)
            forcing.append(dict(**ids, **inputs(x, z)))
            for sensor, obs in x.dropna(subset=["soil"]).groupby("sensor"):
                y = z.loc[obs.index]
                frozen_water = y.frozen.gt(0)
                below = obs.soil.lt(0)
                soil.append(
                    dict(
                        **ids,
                        sensor_m=sensor,
                        n=len(y),
                        negative=below.sum(),
                        zero=obs.soil.eq(0).sum(),
                        profile_ice=frozen_water.sum(),
                        negative_with_ice=(below & frozen_water).sum(),
                        surface_front=y.front.gt(0).sum(),
                        no_frost_module=y.front.lt(0).sum(),
                    )
                )
            v = pd.DataFrame(index=x.index)
            for field, prefix in [("swe", ""), ("depth", "depth_")]:
                delta = z[field] - x[field]
                v[field] = delta.abs()
                v[prefix + "bias"] = delta
                v[prefix + "earlier"] = (z[field] - x[field].shift(-1)).abs()
                v[prefix + "later"] = (z[field] - x[field].shift(1)).abs()
            v["density_bias"] = (z.swe / z.depth).where(common) - density
            v["density_error"] = v.density_bias.abs()
            v["mass"] = (z.swe - x.swe) / density
            v["volume"] = z.depth - z.swe / density
            np.testing.assert_allclose(
                (v.mass + v.volume)[common], v.depth_bias[common], atol=1e-12
            )
            for label, mask in masks.items():
                v[label] = (z.swe.diff() - x.swe.diff()).where(mask)
            means = v.groupby(x.wy).mean()
            counts = v.groupby(x.wy).count()
            budget = z.groupby(x.wy)[
                ["snow", "rain", "release", "ros", "wet", "winter", "melt", "freeze"]
            ].sum(min_count=1)
            through_april = (
                (x.index.month >= 10)
                | (x.index.month < 4)
                | ((x.index.month == 4) & (x.index.day == 1))
            )
            spring = (
                z.loc[through_april]
                .groupby(x.wy)[["snow", "rain", "release", "ros", "melt", "freeze"]]
                .sum(min_count=1)
                .add_prefix("to_apr1_")
            )
            for wy, g in x.groupby("wy"):
                m = frozen.loc[(site, wy)]
                assert (
                    counts.at[wy, "swe"] == m.swe and counts.at[wy, "depth"] == m.depth
                )
                apr = pd.Timestamp(wy, 4, 1)
                a = x.swe[apr]
                b = z.swe[apr] if pd.notna(a) else np.nan
                obs, op, oo = timing(g.swe)
                sim, sp, so = (
                    timing(z.swe.loc[g.index]) if m.annual else (np.nan, pd.NaT, pd.NaT)
                )
                lag = (sp - op).days
                out = (so - oo).days
                rows.append(
                    dict(
                        **ids,
                        wy=wy,
                        swe_n=m.swe,
                        depth_n=m.depth,
                        annual=m.annual,
                        **means.loc[wy],
                        **{
                            f + "_n": counts.at[wy, f]
                            for f in ["earlier", "later", "density_error", *masks]
                        },
                        **budget.loc[wy],
                        **spring.loc[wy],
                        apr_obs=a,
                        apr_sim=b,
                        april_bias=b - a,
                        april_error=abs(b - a),
                        peak_obs=obs,
                        peak_sim=sim,
                        peak_bias=sim - obs,
                        peak_error=abs(sim - obs),
                        peak_date=op,
                        sim_date=sp,
                        peak_lag=lag,
                        peak_days=abs(lag),
                        out_obs=oo,
                        out_sim=so,
                        out_lag=out,
                        out_days=abs(out),
                    )
                )
    save(soil, "soil")
    save(forcing, "forcing")
    save(rows, "years")
    return pd.DataFrame(rows)


def summarize(df):
    sites = df.groupby([*KEYS, "id", "paired", "case"], as_index=False)[METRICS].mean()
    save(sites, "sites")
    paired = sites[sites.paired]
    summary, uncertainty, exclude = [], [], []
    rng = np.random.default_rng(20261226)
    for labels, group in paired.groupby(KEYS):
        key = dict(zip(KEYS, labels, strict=True))
        ids = group.id.unique()
        for case, g in group.groupby("case"):
            summary.append(dict(**key, n=len(ids), case=case, **g[METRICS].mean()))
        scores = group.pivot(index="id", columns="case", values="swe")[CASES]
        if len(ids) > 1:
            for site in ids:
                exclude.append(dict(**key, excluded=site, **scores.drop(site).mean()))
        winters = df[
            (df.weather == key["weather"])
            & (df["mode"] == key["mode"])
            & df.id.isin(ids)
        ]
        for field in ["swe", "depth"]:
            draws = []
            for site in ids:
                panel = (
                    winters[winters.id == site]
                    .pivot(index="wy", columns="case", values=field)[CASES]
                    .dropna(how="all")
                )
                assert panel.notna().all().all() and len(panel)
                draws.append(
                    panel.to_numpy()[
                        rng.integers(len(panel), size=(10000, len(panel)))
                    ].mean(axis=1)
                )
            boot = np.mean(draws, axis=0)
            point = group.groupby("case")[field].mean()[CASES].to_numpy()
            for label, contrast in [
                ("phase-legacy", [-1, 1, 0, 0]),
                ("pack-legacy", [-1, 0, 1, 0]),
                ("both-legacy", [-1, 0, 0, 1]),
                ("both-phase", [0, -1, 0, 1]),
                ("both-pack", [0, 0, -1, 1]),
                ("interaction", [1, -1, -1, 1]),
            ]:
                low, high = np.percentile(boot @ contrast, [2.5, 97.5])
                uncertainty.append(
                    dict(
                        **key,
                        n=len(ids),
                        field=field,
                        change=label,
                        value=point @ contrast,
                        lower=low,
                        upper=high,
                    )
                )
    save(summary, "summary")
    save(uncertainty, "intervals")
    save(exclude, "exclude")


if __name__ == "__main__":
    summarize(evaluate(Path(sys.argv[1])))
