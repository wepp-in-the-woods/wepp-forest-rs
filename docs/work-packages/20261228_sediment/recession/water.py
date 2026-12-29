"""Seasonal diagnostics on fixed GW7 daily histories."""

import json
import math
import sys
import tomllib
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from replay import HERE, STORAGE, WATER, original

DATES = pd.date_range("1980-01-01", "1992-12-31")


def save(table, path):
    table.to_csv(path, index=False, float_format="%.12g")


def inputs(z):
    cols = ["surface_m3", "lateral_m3", "tile_m3", "bottom_drainage_m3"]
    q = np.zeros((len(DATES), len(cols)))
    for i in range(1, 602):
        t = pq.read_table(
            z / f"output/interchange/H{i}.recharge.parquet", columns=["date", *cols]
        )
        np.testing.assert_array_equal(
            t["date"].to_numpy(), DATES.to_numpy().astype("datetime64[D]")
        )
        q += np.column_stack([t[k].to_numpy() for k in cols])
    assert not q[:, 2].any()
    df = pd.DataFrame(
        q / 86400, index=DATES, columns=["surface", "lateral", "tile", "recharge"]
    )
    df["fast"] = df.surface + df.lateral
    f = pq.ParquetFile(z / "output/interchange/H.wat.parquet")
    data = np.zeros((len(DATES), 5))
    offsets = np.array([DATES.get_loc(f"{y}-01-01") for y in range(1980, 1993)])
    for b in f.iter_batches(
        columns=["year", "julian", "Area", "P", "RM", "Snow-Water", "Ep"],
        batch_size=250000,
    ):
        year, j, area, *v = [c.to_numpy() for c in b.columns]
        ix = offsets[year - 1980] + j - 1
        for k, a in enumerate([area, *[a * area for a in v]]):
            data[:, k] += np.bincount(ix, weights=a, minlength=len(DATES))
    np.testing.assert_allclose(data[:, 0], 26579114.487, rtol=1e-6)
    df[["precip_mm", "liquid_mm", "swe_mm", "transpiration_mm"]] = (
        data[:, 1:] / data[:, 0, None]
    )
    return df


def main(z, r, dest):
    dest.mkdir(exist_ok=True)
    archived = pd.read_csv(
        STORAGE / "daily.csv", parse_dates=["date"], index_col="date"
    )
    d = inputs(z).loc[archived.index].copy()
    d["obs"] = archived.observed
    d["event"] = archived.event
    a = json.loads((HERE.parent / "outlet/results/generation.json").read_text())[
        "recession"
    ]
    records = []
    months = []
    for run in WATER:
        folder = original(z, r, run) / "out/interchange"
        g = pd.read_parquet(folder / "gauge_groundwater.parquet")
        g.index = pd.DatetimeIndex(g.date)
        assert g.index.equals(DATES)
        g = g.loc[d.index]
        np.testing.assert_allclose(g.gauge_m3 / 86400, archived[run], rtol=1e-12)
        reach = pd.read_parquet(
            folder / "reach_groundwater.parquet",
            columns=[
                "opening_shallow_m3",
                "spring_m3",
                "spill_admitted_m3",
                "hill_recharge_m3",
                "channel_recharge_m3",
            ],
        )
        h = pd.DataFrame(
            {
                k: reach[k].to_numpy().reshape(-1, 315).sum(axis=1) / 86400
                for k in reach
            },
            index=DATES,
        ).loc[d.index]
        np.testing.assert_allclose(d.recharge, h.hill_recharge_m3, rtol=1e-12)
        x = pd.DataFrame(
            {
                "obs": d.obs,
                "q": archived[run],
                "routed": g.routed_m3 / 86400,
                "regional": g.regional_gain_m3 / 86400,
                "deep": g.deep_seepage_m3 / 86400,
                "spill": h.spill_admitted_m3,
                "spring": h.spring_m3,
                "channel_recharge": h.channel_recharge_m3,
                "fast": d.fast,
                "recharge": d.recharge,
                "stock_mm": 1000 * g.opening_aquifer_m3 / g.basin_area_m2,
            }
        )
        np.testing.assert_allclose(x.q, x.routed + x.regional, rtol=1e-12, atol=1e-13)
        x["channel_net"] = x.routed - x.fast - x.spill - x.spring
        config = tomllib.loads(
            (original(z, r, run) / "runs/gw.channel.toml").read_text()
        )
        ((tau, local),) = {
            (row["shallow_turnover_days"], row["local_return_fraction"])
            for row in config["reaches"]
        }
        loss = -np.expm1(-1 / tau)
        np.testing.assert_allclose(
            x.deep, h.opening_shallow_m3 * loss * (1 - local), atol=1e-13
        )
        x["opening_only"] = np.nan
        x["both_stocks"] = np.nan
        for year in range(1982, 1993):
            s = x.loc[f"{year}-07-01" : f"{year}-09-29"].copy()
            assert len(s) == 91
            s0 = s.stock_mm.iloc[0]
            stock = s0 / (1 + a * s0 * np.arange(92))
            no_input = -np.diff(stock) * g.basin_area_m2.iloc[0] / 86400000
            actual = s.stock_mm.to_numpy()
            scale = g.basin_area_m2.iloc[0] / 86400000
            np.testing.assert_allclose(
                s.regional, scale * a * actual**2 / (1 + a * actual), rtol=1e-12
            )
            np.testing.assert_allclose(
                np.diff(actual) * scale,
                (s.deep - s.regional).to_numpy()[:-1],
                atol=1e-13,
            )
            assert np.isclose(no_input[0], s.regional.iloc[0])
            assert (no_input <= s.regional + 1e-12).all()
            x.loc[s.index, "opening_only"] = no_input
            s["opening_only"] = no_input
            # Drain both opening stores with no more shallow recharge.
            # Keep the actual routed term outside this regional-only calculation.
            still = s0
            releases = []
            initial = s.deep.iloc[0]
            for day in range(len(s)):
                remain = still / (1 + a * still)
                releases.append((still - remain) * scale)
                still = remain + initial * np.exp(-day / tau) / scale
            s["both_stocks"] = releases
            assert (s.opening_only <= s.both_stocks + 1e-12).all()
            assert (s.both_stocks <= s.regional + 1e-12).all()
            x.loc[s.index, "both_stocks"] = releases
            # Recompute each sum so roundoff in a rolling update cannot split tied weeks.
            end = s.obs.rolling(7).apply(math.fsum, raw=True).idxmin()
            low = s.loc[end - pd.Timedelta(days=6) : end]
            for label, part in [
                ("early", s.head(7)),
                ("late", s.tail(7)),
                ("low", low),
                ("summer", s),
            ]:
                records.append(
                    {
                        "run": run,
                        "year": year,
                        "period": label,
                        "start": part.index[0],
                        "end": part.index[-1],
                        **part.mean().to_dict(),
                    }
                )
        for m, part in x.groupby(x.index.month):
            months.append(
                {
                    "run": run,
                    "month": m,
                    "days": len(part),
                    **part.drop(columns=["opening_only", "both_stocks"])
                    .mean()
                    .to_dict(),
                    "bias_pct": 100 * (part.q.sum() / part.obs.sum() - 1),
                }
            )
        for k in [
            "q",
            "routed",
            "regional",
            "opening_only",
            "both_stocks",
            "spill",
            "spring",
            "stock_mm",
            "deep",
            "channel_net",
        ]:
            d[run + "_" + k] = x[k]
    save(pd.DataFrame(records), dest / "summer.csv")
    save(pd.DataFrame(months), dest / "months.csv")
    save(d.rename_axis("date").reset_index(), dest / "water.csv")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
