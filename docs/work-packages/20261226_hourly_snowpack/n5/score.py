"""Apply the fixed N5 masks. Bootstrap identical calendar years across treatments."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from stage import CEDAR, HERE, PKG, load

S8 = PKG / "20261222_s8_blackwood"
S12 = PKG / "20261223_blackwood_diagnosis/calibrated"
ref = load(S8 / "calibration/score.py")
masks = pd.read_csv(HERE / "masks.csv")
centers = pd.read_csv(HERE / "centers.csv", parse_dates=["date"])
cases = ["legacy", "phase", "pack", "both"]


def dates(row):
    result = pd.DatetimeIndex(
        [d for pair in row.dates.split() for d in pd.date_range(*pair.split(".."))]
    )
    assert len(result) == row.eligible and result.is_unique
    return result


def bootstrap(df, weights):
    a, b = df.sim, df.obs
    mat = (
        pd.DataFrame({"n": 1.0, "a": a, "b": b, "aa": a * a, "bb": b * b, "ab": a * b})
        .groupby(a.index.year)
        .sum()
    )
    n, s, o, ss, oo, so = (weights @ mat.to_numpy()).T
    v = ss - s * s / n
    u = oo - o * o / n
    r = (so - o * s / n) / np.sqrt(v * u)
    return {
        "nse": 1 - (ss + oo - 2 * so) / u,
        "kge": 1 - np.sqrt((r - 1) ** 2 + (np.sqrt(v / u) - 1) ** 2 + (s / o - 1) ** 2),
        "bias_pct": 100 * (s / o - 1),
    }


def timing(y):
    v = y.to_numpy()
    return np.average(np.arange(len(v)), weights=v), np.searchsorted(
        v.cumsum(), v.sum() / 2
    )


def peaks(y, basin, period):
    chosen = centers.query("basin==@basin")
    if basin == "cedar":
        chosen = chosen[chosen.pool == period]
    rows = []
    for p in chosen.itertuples():
        z = y.loc[p.date - pd.Timedelta(days=3) : p.date + pd.Timedelta(days=3)]
        assert len(z) == 7
        np.testing.assert_allclose(z.obs.iloc[3], p.obs, rtol=1e-9)
        v = z.sim.iloc[2:5]
        lag = min(range(-1, 2), key=lambda i: (-v.iloc[i + 1], abs(i)))
        rows.append(
            {
                "pool": p.pool,
                "rank": p.rank,
                "date": p.date.date(),
                "obs": p.obs,
                "same": v.iloc[1],
                "best": v.max(),
                "lag": lag,
                "obs7": z.obs.sum() * 86400,
                "sim7": z.sim.sum() * 86400,
                "obs3": z.obs.iloc[4:].sum() * 86400,
                "sim3": z.sim.iloc[4:].sum() * 86400,
            }
        )
    return pd.DataFrame(rows)


def reduction(z):
    def bias(x, y):
        return 100 * (x.sum() / y.sum() - 1)

    return {
        "same_pct": bias(z.same, z.obs),
        "best_pct": bias(z.best, z.obs),
        "lag": z.lag.mean(),
        "abs_lag": z.lag.abs().mean(),
        "missed": int((z.best < z.obs / 2).sum()),
        "week_pct": bias(z.sim7, z.obs7),
        "tail_pct": bias(z.sim3, z.obs3),
    }


def write(name, rows):
    pd.DataFrame(rows).to_csv(HERE / (name + ".csv"), index=False, float_format="%.10g")


def subdaily(case, y):
    root = case / "retry" if (case / "retry/out").is_dir() else case
    blocks = pd.read_csv(HERE / "blocks.csv", parse_dates=["start"])
    daily = {}
    for line in (root / "blocks.log").open():
        if line.startswith("OUT "):
            _, year, julian, array = line.split(" ", 3)
            d = pd.to_datetime(year + julian.zfill(3), format="%Y%j")
            a = np.array(json.loads(array))
            assert len(a) == 145 and d not in daily
            q = ((a[1:] + a[:-1]) / 2).reshape(48, 3).mean(axis=1)
            np.testing.assert_allclose(q.mean(), y.at[d, "q"], rtol=np.finfo("f4").eps)
            daily[d] = q
    assert len(daily) == 10
    blocks["sim"] = [
        daily[t.normalize()][t.hour * 2 + t.minute // 30] for t in blocks.start
    ]
    return blocks


def main(root):
    results = {}

    def add(table, **k):
        results.setdefault(table, []).append(k)

    _gauge, loads, events, windows = ref.observations()
    for basin in ["blackwood", "cedar"]:
        black = basin == "blackwood"
        if black:
            obs = pd.read_csv(S12 / "daily.csv", parse_dates=["date"], index_col="date")
        else:
            obs = pd.read_csv(
                CEDAR / "frost/daily.csv", parse_dates=["date"], index_col="date"
            ).rename(columns={"Observed": "obs"})
        daily = obs[["obs", "estimated"]].copy()
        mass = pd.DataFrame({"obs": loads})
        runs = {}
        for mode in "DS":
            for name in cases:
                key = mode + "-" + name
                case = root / basin / key
                if not (case / "all.parquet").exists():
                    continue
                v = pd.read_parquet(case / "all.parquet")
                runs[key] = v
                add(
                    "account",
                    basin=basin,
                    model=key,
                    **json.loads((case / "summary.json").read_text()),
                )
                daily[key] = v.q
                if black:
                    mass[key] = v.outlet_kg
                    total, event = ref.sediment(mass[key], loads, events, windows)
                    add("loads", model=key, **total)
                    for entry in event.to_dict("records"):
                        add("windows", model=key, **entry)
                    for row in subdaily(case, v).to_dict("records"):
                        add("storms", model=key, **row)
        if black:
            daily["F"] = obs.F
            daily["F_flag"] = obs.F_flag
            write("sediment", mass.reset_index())
        write(basin, daily.reset_index())
        for period, mask in masks[masks.basin == basin].groupby("period"):
            pairs = {}
            for row in mask.itertuples():
                ix = dates(row)
                n = ix.year.nunique()
                weights = np.random.default_rng(20261226).multinomial(
                    n, np.full(n, 1 / n), size=10000
                )
                for key in list(runs) + (["F"] if black else []):
                    meta = {"basin": basin, "period": period, "model": key}
                    y = daily.loc[ix, [key, "obs"]].rename(columns={key: "sim"})
                    assert np.isfinite(y).all().all()
                    for step, df in [
                        ("day", y),
                        ("month", y.resample("MS").mean().dropna()),
                    ]:
                        score = ref.flow(df.sim, df.obs)
                        err = (y.sim - y.obs).sum() * 86400 / 1e6
                        add(
                            "skill",
                            **meta,
                            selection=row.selection,
                            step=step,
                            n=len(df),
                            volume_Mm3=err,
                            abs_volume_Mm3=abs(err),
                            **score,
                        )
                        if row.selection == "all" and key != "F":
                            boot = bootstrap(df, weights)
                            pairs[key, step] = boot
                            for metric, q in boot.items():
                                base = pairs[key[0] + "-legacy", step][metric]
                                lo, hi = np.quantile(q - base, [0.025, 0.975])
                                add(
                                    "paired",
                                    **meta,
                                    step=step,
                                    metric=metric,
                                    lo=lo,
                                    hi=hi,
                                )
                    if row.selection != "all":
                        continue
                    for year, z in y[y.index.month.isin([4, 5, 6, 7])].groupby(
                        lambda t: t.year
                    ):
                        assert len(z) == 122
                        oc, oh = timing(z.obs)
                        sc, sh = timing(z.sim)
                        add(
                            "timing",
                            **meta,
                            year=year,
                            obs_centroid=oc,
                            sim_centroid=sc,
                            obs_half=oh,
                            sim_half=sh,
                            centroid_lag=sc - oc,
                            half_lag=sh - oh,
                        )
                    for month, z in y.groupby(y.index.month):
                        add(
                            "season",
                            **meta,
                            month=month,
                            observed=z.obs.mean(),
                            sim=z.sim.mean(),
                            bias_pct=100 * (z.sim.sum() / z.obs.sum() - 1),
                        )
                    p = peaks(y, basin, period)
                    for entry in p.to_dict("records"):
                        add("events", **meta, **entry)
                    for pool, z in p.groupby("pool"):
                        for top in [20, 50]:
                            add(
                                "floods",
                                **meta,
                                pool=pool,
                                n=top,
                                **reduction(z.iloc[:top]),
                            )
    for k, v in results.items():
        write(k, v)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
