"""Isolated albedo experiment. All fitting uses early Col de Porte reflectivity only."""

import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def run(exe, values, *args):
    b = np.asarray(values, dtype="<f8").tobytes()
    return np.frombuffer(subprocess.check_output([exe, *args], input=b), dtype="<f8")


def starts(x):
    return x.index.to_series().diff().ne(pd.Timedelta(hours=1))


def valid(x):
    return x.sw.gt(20) & x.depth.gt(0) & x.albedo.between(0, 1)


def fit(exe, x):
    assert x.season.max() == 2002
    w = x.sw.where(valid(x), 0.0)
    constant = np.average(x.albedo.fillna(0), weights=w)
    rows = np.column_stack([starts(x), x.snow, w / w.sum(), x.albedo.fillna(0)])
    low = np.log([6.0, 0.05])
    high = np.log([60 * 24.0, 100.0])
    a, b = low, high
    grids = []
    for level, count in enumerate([61, 21, 21, 21]):
        step = (b - a) / (count - 1)
        params = np.exp(
            np.stack(np.meshgrid(*np.linspace(a, b, count).T), axis=-1).reshape(-1, 2)
        )
        values = np.r_[len(x), rows.ravel(), params.ravel()]
        error = np.sqrt(run(exe, values))
        best = error.argmin()
        frame = pd.DataFrame(params, columns=["tau_h", "refresh_mm"])
        grids.append(
            frame.assign(level=level, rmse=error, winner=np.arange(len(frame)) == best)
        )
        center = np.log(params[best])
        a = np.maximum(low, center - step)
        b = np.minimum(high, center + step)
    return constant, pd.concat(grids, ignore_index=True)


def estimate(x, snow, tau, scale):
    # Independent recurrence. Snow arrives at hour start, then the
    # exposed surface ages exponentially under constant hourly irradiance.
    f = 0.0
    result = []
    decay = math.exp(-1 / tau)
    for initial, amount in zip(starts(x), snow, strict=True):
        if initial:
            f = 0.0
        f = 1 - (1 - f) * math.exp(-amount / scale)
        result.append(0.5 + 0.3 * f * tau * (1 - decay))
        f *= decay
    alpha = pd.Series(result, index=x.index)
    assert alpha.between(0.5, 0.8).all()
    return alpha


def bins(x):
    on = x.depth.gt(0)
    blocks = (~on | starts(x)).cumsum()
    snow = x.snow.gt(0) & on
    clock = x.index.to_series()
    age = (clock - clock.where(snow).groupby(blocks).ffill()).dt.total_seconds() / 3600
    valid_hours = valid(x) & x.p.eq(0) & age.gt(0)
    v = x[valid_hours].copy()
    v["age"] = pd.cut(
        age[valid_hours],
        [0, 24, 72, 168, 336, np.inf],
        labels=["0–1", "1–3", "3–7", "7–14", ">14"],
    )
    v["event"] = snow.cumsum()
    v["reflected"] = v.sw * v.albedo
    events = v.groupby(["event", "age"], observed=True)[["sw", "reflected"]].sum()
    pairs = (events.reflected / events.sw).unstack()
    for label, mask in [
        ("all", np.ones(len(v), bool)),
        ("DJF", v.index.month.isin([12, 1, 2])),
        ("MAM", v.index.month.isin([3, 4, 5])),
    ]:
        for band, g in v[mask].groupby("age", observed=True):
            row = {
                "season": label,
                "days": band,
                "hours": len(g),
                "albedo": g.reflected.sum() / g.sw.sum(),
            }
            if label == "all" and band != "0–1":
                delta = (pairs["0–1"] - pairs[band]).dropna()
                row.update(
                    events=len(delta),
                    declined=delta.gt(0).sum(),
                    mean_drop=delta.mean(),
                )
            yield row


def metrics(g):
    w = g.sw
    z = {
        "hours": len(g),
        "solar": w.sum(),
        "observed": np.average(g.albedo, weights=w),
        "absorbed": ((1 - g.albedo) * w).mean(),
    }
    z["oracle_rmse"] = np.sqrt(np.average((g.albedo - z["observed"]) ** 2, weights=w))
    for field in ["fixed", "constant", "age"]:
        error = g[field] - g.albedo
        z.update(
            {
                field: np.average(g[field], weights=w),
                field + "_rmse": np.sqrt(np.average(error**2, weights=w)),
                field + "_bias": (-error * w).mean(),
                field + "_mae": (error * w).abs().mean(),
            }
        )
    return z


def score(x, site, phase):
    z = x[valid(x)]
    for panel, frame in (
        [("train", z[z.season <= 2002]), ("later", z[z.season > 2002])]
        if site == "CDP"
        else [("transfer", z)]
    ):
        for sample, part in [
            ("all", frame),
            ("DJF", frame[frame.index.month.isin([12, 1, 2])]),
            ("MAM", frame[frame.index.month.isin([3, 4, 5])]),
            ("wet", frame[frame.p.gt(0)]),
            ("dry", frame[frame.p.eq(0)]),
            ("depth_ge_10cm", frame[frame.depth.ge(0.1)]),
            ("depth_ge_30cm", frame[frame.depth.ge(0.3)]),
            ("summer", frame[frame.index.month.isin([7, 8])]),
            *frame.groupby("season"),
            *(
                (f"deep_{yr}", part)
                for yr, part in frame[frame.depth.ge(0.1)].groupby("season")
            ),
        ]:
            if part.empty:
                continue
            yield {
                "site": site,
                "phase": phase,
                "panel": panel,
                "sample": str(sample),
                **metrics(part),
            }


def uncertainty(table):
    rng = np.random.default_rng(20261226)
    annual = table[table["sample"].str.fullmatch(r"(deep_)?[0-9]{4}")].copy()
    annual["support"] = np.where(
        annual["sample"].str.startswith("deep"), "depth_ge_10cm", "all"
    )
    for keys, g in annual.groupby(["site", "phase", "panel", "support"]):
        index = rng.integers(0, len(g), size=(10000, len(g)))
        n = g.hours.to_numpy()
        for name in ["fixed", "constant"]:
            change = (g.age_mae - g[name + "_mae"]).to_numpy()
            sample = (n * change)[index].sum(axis=1) / n[index].sum(axis=1)
            yield {
                "site": keys[0],
                "phase": keys[1],
                "panel": keys[2],
                "support": keys[3],
                "reference": name,
                "change": np.average(change, weights=n),
                "lower": np.quantile(sample, 0.025),
                "upper": np.quantile(sample, 0.975),
                "better": (change < 0).sum(),
                "years": len(g),
            }


def main(folder):
    exe = folder / "fit"
    subprocess.run(
        ["rustc", "--edition", "2024", "-O", HERE / "fit.rs", "-o", exe], check=True
    )
    x = pd.read_parquet(folder / "CDP.parquet")
    constant, grid = fit(exe, x[x.season <= 2002])
    print(grid[grid.winner])
    opt = grid[grid.winner].iloc[-1]
    stats = []
    for site in ["CDP", "WFJ"]:
        v = pd.read_parquet(folder / (site + ".parquet"))
        v["fixed"] = 0.5
        v["constant"] = constant
        for phase in ["archive", "HP"] if site == "CDP" else ["HP"]:
            snow = (
                v.snow if phase == "archive" else run(exe, v[["p", "air", "dew"]], "hp")
            )
            assert ((snow >= 0) & (snow <= v.p)).all()
            v["age"] = estimate(v, snow, opt.tau_h, opt.refresh_mm)
            stats.extend(score(v, site, phase))
            v.to_parquet(folder / (site + phase + ".parquet"))
    table = pd.DataFrame(stats)
    np.testing.assert_allclose(table.iloc[0].age_rmse, opt.rmse, atol=1e-12, rtol=0.0)
    print(table[table["sample"] == "all"].round(4).to_string(index=False))
    for name, data in [
        ("search", grid),
        ("comparison", table),
        ("paired", uncertainty(table)),
        ("age", bins(x)),
    ]:
        pd.DataFrame(data).to_csv(
            folder / (name + ".csv"), index=False, float_format="%.11g"
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
