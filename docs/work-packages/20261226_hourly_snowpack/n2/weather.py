"""N2 daily weather surrogates and full-history verification on supplied precipitation."""

import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
N1 = HERE.parent / "n1"
SRC = HERE.parents[3] / "src/continuous"
sys.path.insert(0, str(N1))
# isort: split
from verify_column import prior, run

# isort: split
from heat import CLEAR
from sources import smet, verify

WEATHER = [
    "daily_air",
    "potential",
    "legacy_cloud",
    "du_cloud",
    "shortwave",
    "instant",
    "scalar",
    "h4",
    "embedded",
    "hourly_air",
    "h4_dew",
    "embedded_dew",
]
SIGMA = 5.670374419e-8
BLACK = SIGMA * 273.15**4


def build(folder):
    # Keep the production smoothed-air profiles and midnight solve. Adapt
    # only the reader of daily values because seasons start outside January.
    source = (SRC / "temperature.rs").read_text()
    head = source[source.index("use std::f64") : source.index("/// Build once")]
    funcs = source[source.index("struct Profile") : source.index("#[cfg(test)]")]
    driver = (
        (HERE / "weather.rs")
        .read_text()
        .replace("../../../../src/continuous/", str(SRC) + "/")
    )
    code = (
        driver
        + f'\n#[path="{SRC}/temperature/coefficients.rs"] mod coefficients;\n'
        + head
        + funcs
    )
    subprocess.run(
        ["rustc", "--edition", "2024", "-O", "-", "-o", folder / "weather"],
        input=code.encode(),
        check=True,
    )
    for mode in "DS":
        cfg = ["--cfg", "standard"] if mode == "S" else []
        subprocess.run(
            [
                "rustc",
                "--edition",
                "2024",
                "-O",
                *cfg,
                N1 / "column.rs",
                "-o",
                folder / mode,
            ],
            check=True,
        )


def sat(t):
    return 0.611 * np.exp(17.3 * t / (237.3 + t))


def swiss(folder):
    a = smet(folder / "w.smet")
    assert (
        a.index.is_unique
        and a.index.to_series().diff().iloc[1:].eq(pd.Timedelta(minutes=30)).all()
    )
    x = pd.DataFrame(index=a.index[a.index.minute == 0])
    pair = a.rolling(2)
    x["air"] = a.TA - 273.15
    ratio = a.RH.where(a.RH.gt(0)).clip(upper=1)
    log = np.log(ratio * sat(a.TA - 273.15) / 0.611)
    x["dew"] = 237.3 * log / (17.3 - log)
    x["sw"] = pair.ISWR.mean()
    x["lw"] = pair.ILWR.mean()
    x["albedo"] = (pair.OSWR.mean() / x.sw.where(x.sw > 0)).where(
        lambda v: v.between(0, 1)
    )
    x["p"] = pair.PSUM.sum()
    x["depth"] = a.HS / 100
    x["wind"] = a.VW
    x["season"] = x.index.year + (x.index.month >= 8)
    good = x[["air", "dew", "sw", "wind", "p"]].notna().all(axis=1)
    x = x.loc[good.groupby(x.index.normalize()).transform("sum") == 24].copy()
    x["dry"] = x.p.groupby(
        x.index.to_series().diff().ne(pd.Timedelta(hours=1)).cumsum()
    ).transform(lambda g: g.rolling(24).sum() == 0)
    return x


def weather(x, lat, folder):
    days = x.index.normalize()
    rh = (100 * sat(x.dew) / sat(x.air)).clip(upper=100.0)
    g = x.groupby(days)
    h = rh.groupby(days)
    solar = g.sw.sum() * 0.0036
    a = np.column_stack(
        [
            np.full(len(g), lat),
            solar.index.day_of_year,
            g.air.min(),
            g.air.max(),
            g.p.sum(),
            solar,
            g.dew.mean(),
            h.min(),
            h.max(),
            x.air.values.reshape(-1, 24),
            x.dew.values.reshape(-1, 24),
        ]
    ).astype("<f8")
    assert np.isfinite(a).all()
    breaks = (
        np.flatnonzero(solar.index.to_series().diff().iloc[1:].ne(pd.Timedelta(days=1)))
        + 1
    )
    y = np.concatenate(
        [run(folder / "weather", part.tobytes()) for part in np.split(a, breaks)]
    ).reshape(len(x), len(WEATHER))
    v = pd.DataFrame(y, index=x.index, columns=WEATHER)
    eps = np.finfo("f4").eps
    np.testing.assert_allclose(
        v.shortwave.groupby(days).sum() * 0.0036, solar, rtol=4 * eps, atol=0.0
    )
    assert (v.shortwave >= 0).all() and v.du_cloud.between(0, 1).all()
    for f in ["min", "max"]:
        np.testing.assert_array_equal(
            v.daily_air.groupby(days).agg(f), g.air.agg(f).astype("f4")
        )
    v["daily_dew"] = g.dew.transform("mean")
    v["daily_wind"] = g.wind.transform("mean")
    for key, air, dew in [
        ("instant", x.air, x.dew),
        ("scalar", v.daily_air, v.daily_dew),
        ("h4", v.daily_air, v.h4_dew),
        ("embedded", x.air, v.embedded_dew),
        ("hourly_air", x.air, v.daily_dew),
    ]:
        t = air.astype("f4").astype(float)
        k = t + 273.15
        clear = (
            59.38
            + 113.7 * (k / 273.16) ** 6
            + 96.96 * np.sqrt(4650 * sat(np.minimum(t, dew)) / (25 * k))
        )
        black = SIGMA * k**4
        emissivity = clear / black
        assert emissivity.between(0.0, 1.0).all()
        f = 0.84 * ((0.80 - solar.reindex(days).to_numpy() / v.potential) / 0.65).clip(
            0, 1
        )
        np.testing.assert_allclose(
            v[key], ((1 - f) * emissivity + f) * black, atol=1e-11, rtol=0.0
        )
    v["forest"] = BLACK + prior.B * x.air - CLEAR * (1 - v.legacy_cloud)
    v["forest_daily"] = BLACK + prior.B * v.daily_air - CLEAR * (1 - v.legacy_cloud)
    return x.join(v)


def samples(x):
    snow = x.depth.gt(0)
    yield "all", x.lw.notna()
    yield "snow", snow
    yield "dry_night", snow & x.dry & x.sw.eq(0)
    yield "dry_sun", snow & x.dry & x.sw.gt(20)
    yield "wet", snow & x.p.gt(0)
    if "rain" in x:
        yield "rain", snow & x.rain.gt(0)
    for season, months in [("winter", [12, 1, 2]), ("spring", [3, 4, 5])]:
        yield season, snow & x.index.month.isin(months)


def score(site, x, folder):
    rows = []
    annual = []
    for tag, mask in samples(x):
        a = x[mask & x.lw.notna()]
        for field in [
            "forest",
            "forest_daily",
            "instant",
            "scalar",
            "h4",
            "embedded",
            "hourly_air",
            "shortwave",
        ]:
            obs = a.sw if field == "shortwave" else a.lw
            delta = a[field] - obs
            rows.append(
                {
                    "site": site,
                    "sample": tag,
                    "field": field,
                    "hours": len(a),
                    "observed": obs.mean(),
                    "estimate": a[field].mean(),
                    "bias": delta.mean(),
                    "mae": delta.abs().mean(),
                    "rmse": np.sqrt((delta**2).mean()),
                    "worst": delta.abs().idxmax(),
                    "largest": delta.abs().max(),
                }
            )
            for year, d in delta.groupby(a.season):
                annual.append(
                    {
                        "site": site,
                        "sample": tag,
                        "field": field,
                        "end_year": year,
                        "hours": len(d),
                        "bias": d.mean(),
                        "mae": d.abs().mean(),
                        "rmse": np.sqrt((d**2).mean()),
                    }
                )
    print(
        pd.DataFrame(rows).query('sample=="snow"')[
            ["field", "hours", "bias", "mae", "rmse"]
        ],
        flush=True,
    )
    return rows, annual


def absorption(site, x):
    # Comparison only. Keep snow presence and reflectivity out of the forcing.
    valid = x.albedo.notna() & x.sw.gt(20) & x.depth.gt(0) & x.lw.notna()
    for tag, mask in samples(x):
        if tag == "all" or not (valid & mask).any():
            continue
        a = x[valid & mask]
        obs = (1 - a.albedo) * a.sw
        yield {
            "site": site,
            "sample": tag,
            "hours": len(a),
            "albedo": 1 - obs.sum() / a.sw.sum(),
            "observed": obs.mean(),
            "fixed": (a.sw * 0.5).mean(),
            "estimated": (a.shortwave * 0.5).mean(),
            "reflection_bias": (a.sw * 0.5 - obs).mean(),
            "timing_bias": ((a.shortwave - a.sw) * 0.5).mean(),
            "longwave_bias": (a.scalar - a.lw).mean(),
            "combined_bias": (a.shortwave * 0.5 - obs + a.scalar - a.lw).mean(),
        }


def main(source, archive, folder):
    verify(source)
    folder.mkdir(exist_ok=True, parents=True)
    build(folder)
    cdp = pd.read_parquet(archive / "observed.parquet")
    rows = []
    annual = []
    sun = []
    for site, x, lat in [("CDP", cdp, 45.30), ("WFJ", swiss(source), 46.82962)]:
        print(site, len(x), flush=True)
        y = weather(x, lat, folder)
        y.to_parquet(folder / (site + ".parquet"))
        a, b = score(site, y, folder)
        rows.extend(a)
        annual.extend(b)
        sun.extend(absorption(site, y))
    for name, data in [("radiation", rows), ("years", annual), ("absorption", sun)]:
        pd.DataFrame(data).to_csv(
            folder / (name + ".csv"), index=False, float_format="%.11g"
        )


if __name__ == "__main__":
    main(*[Path(p).resolve() for p in sys.argv[1:]])
