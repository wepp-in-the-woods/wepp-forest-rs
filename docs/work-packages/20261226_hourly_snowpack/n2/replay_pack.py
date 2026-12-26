"""Isolate incoming radiation, holding measured arrivals and the N1 pack fixed."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from weather import CLEAR, prior, run

# isort: split
from verify_column import COUPLED, FIELDS, convert, storms

# Name, meteorology for air and heat, sunlight, incoming longwave.
CASES = [
    ("observed", "hourly", "sw", "lw"),
    ("lw_only", "hourly", "sw", "instant"),
    ("sw_only", "hourly", "shortwave", "lw"),
    ("radiation", "hourly", "shortwave", "instant"),
    ("measured_daily", "daily", "shortwave", "lw"),
    ("empirical", "daily", "shortwave", None),
    ("scalar", "daily", "shortwave", "scalar"),
    ("h4", "daily", "shortwave", "h4"),
    ("hourly_air", "embedded", "shortwave", "hourly_air"),
    ("embedded", "embedded", "shortwave", "embedded"),
]


def replay(x, folder, mode, key, met, sw, lw):
    w = x[["season", "first", "p", "snow", "rain"]].copy()
    w["air"] = (x.daily_air if met == "daily" else x.air).astype("f4").astype(float)
    dew = x.dew if met == "hourly" else x.daily_dew
    mph = (x.wind if met == "hourly" else x.daily_wind) * 3600 / 1609
    # Same open-site wind and rain terms as the Col de Porte harness.
    factor = np.where(mph > 0, 0.0084 * mph * 1.57 * 10 ** (-1 / 6), 0.045)
    loss = 25.4 * 1.8 / 24 * prior.F * factor
    wind = loss * np.where(mph > 0, 0.22 * w.air + 0.78 * dew, w.air)
    rain_heat = (
        0.0254 * 0.007 * (w.rain / 1000 * 39.37) * 1.8 * np.where(dew > 0, dew, w.air)
    )
    fields = [w["first"], w.air, w.snow / 1000, w.rain / 1000, rain_heat]
    albedo = 0.50
    if lw:
        fields.extend([x[sw], np.full(len(w), albedo), x[lw], wind, loss])
        args = ["fluxes"]
    else:
        net = prior.B * w.air - CLEAR * (1 - x.legacy_cloud)
        fields.extend(
            [
                (wind + (1 - albedo) * x[sw] + net) / (1000 * prior.F),
                (loss + prior.B) / (1000 * prior.F),
            ]
        )
        args = []
    data = np.column_stack(fields).astype("<f8")
    assert np.isfinite(data).all()
    out = run(folder / mode, data.tobytes(), *args)
    y = convert(
        pd.DataFrame(
            out.reshape(len(x), len(FIELDS)).copy(), index=x.index, columns=FIELDS
        )
    )
    y["rain_heat"] = rain_heat * 1000
    return w, y


def measures(x, y, events):
    err = y.swe - x.manual
    valid = prior.complete(x)
    z = {
        "pits": err.count(),
        "obs_swe": x.manual.mean(),
        "pit_swe": y.swe[x.manual.notna()].mean(),
        "bias": err.mean(),
        "mae": err.abs().mean(),
        "worst": err.abs().idxmax(),
        "largest": err.abs().max(),
        "depth_bias": (y.depth - x.depth).mean(),
        "depth_mae": (y.depth - x.depth).abs().mean(),
    }
    for label, mask in [
        ("snow", valid),
        ("winter", valid & x.index.month.isin([12, 1, 2])),
        ("spring", valid & x.index.month.isin([3, 4, 5])),
        ("rain", valid & x.rain.gt(0)),
    ]:
        d = (y.out - x.q5)[mask]
        z.update(
            {
                label + "_hours": len(d),
                label + "_bias": d.mean(),
                label + "_mae": d.abs().mean(),
            }
        )
    start = x.index.get_indexer(events.start)
    end = x.index.get_indexer(events.end)
    for name, func in [
        ("volume", sum),
        ("tail", lambda v: v[-24:].sum()),
        ("peak", max),
    ]:
        for observed, field in [(True, x.q5), (False, y.out)]:
            values = field.to_numpy()
            a = np.array(
                [func(values[i : j + 1]) for i, j in zip(start, end, strict=True)]
            )
            if observed:
                np.testing.assert_allclose(a, events[name], rtol=1e-9)
        z["obs_" + name] = events[name].mean()
        z[name] = a.mean()
        z[name + "_mae"] = abs(a - events[name]).mean()
    return z


def intervals(years):
    a = pd.DataFrame(years).query('mode=="D"')
    p = a.pivot(index="season", columns="case", values="mae")
    n = a.groupby("season").pits.first().to_numpy()
    rng = np.random.default_rng(20261226)
    draws = rng.integers(0, len(n), size=(10000, len(n)))
    for case in p.columns.drop("scalar"):
        change = (p.scalar - p[case]).to_numpy()
        resampled = (change * n)[draws].sum(axis=1) / n[draws].sum(axis=1)
        lo, hi = np.quantile(resampled, [0.025, 0.975])
        yield {
            "reference": case,
            "scalar_minus_reference": np.average(change, weights=n),
            "lower": lo,
            "upper": hi,
            "improved": (change < 0).sum(),
            "winters": len(n),
        }


def main(folder):
    x = pd.read_parquet(folder / "CDP.parquet")
    assert x.manual.count() == 297 and prior.complete(x).sum() == 58440
    events = pd.read_csv(COUPLED / "events.csv", parse_dates=["start", "end"]).query(
        "source=='q5'"
    )
    assert len(events) == 308
    scores = []
    years = []
    balances = []
    for mode in "DS":
        for case in CASES:
            key = case[0]
            w, y = replay(x, folder, mode, *case)
            if key in ("scalar", "h4", "hourly_air", "embedded"):
                # Restrict the pack driver to its actual operational inputs.
                inputs = [
                    "season",
                    "first",
                    "p",
                    "rain",
                    "snow",
                    "daily_wind",
                    "daily_dew",
                    case[2],
                    case[3],
                    "daily_air" if case[1] == "daily" else "air",
                ]
                _, limited = replay(x[inputs], folder, mode, *case)
                pd.testing.assert_frame_equal(y, limited, check_exact=True)
            balances.extend(prior.audit(w, y, mode, key))
            water, heat = storms(w, y, events)
            scores.append(
                dict(
                    mode=mode,
                    case=key,
                    **measures(x, y, events),
                    event_water=water,
                    event_heat=heat,
                )
            )
            for winter, g in x.groupby("season"):
                a = y.loc[g.index]
                err = a.swe - g.manual
                years.append(
                    {
                        "mode": mode,
                        "case": key,
                        "season": winter,
                        "pits": err.count(),
                        "bias": err.mean(),
                        "mae": err.abs().mean(),
                        "bare_pits": a.swe[g.manual.notna()].eq(0).sum(),
                        "peak": a.swe.max(),
                        "peak_date": a.swe.idxmax(),
                        "depth_mae": (a.depth - g.depth).abs().mean(),
                    }
                )
            if mode == "D":
                y.to_parquet(folder / (key + ".parquet"))
    for name, data in [
        ("pack", scores),
        ("winters", years),
        ("balances", balances),
        ("intervals", intervals(years)),
    ]:
        pd.DataFrame(data).to_csv(
            folder / (name + ".csv"), index=False, float_format="%.11g"
        )
    print(
        pd.DataFrame(scores)[
            [
                "mode",
                "case",
                "bias",
                "mae",
                "depth_mae",
                "snow_mae",
                "rain_mae",
                "volume",
                "peak",
                "tail",
            ]
        ]
        .round(4)
        .to_string(index=False)
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
