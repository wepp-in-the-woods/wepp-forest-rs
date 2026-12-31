"""Paired reach boundaries on the ten complete sediment comparison years."""

import hashlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd


def native_tables(path):
    hills = []
    reaches = []
    for line in path.read_text().splitlines():
        v = line.split()
        if not v:
            continue
        if v[:3] == ["ANNUAL", "SUMMARY", "FOR"]:
            year = int(v[-1])
        if v[0] == "Hill" and len(v) == 11:
            hills.append((year, int(v[1]), float(v[7])))
        if v[0] == "Channel" and len(v) == 10:
            reaches.append(
                (year, 601 + int(v[1]), float(v[2]), float(v[3]), float(v[4]))
            )
    return (
        pd.DataFrame(hills, columns=["year", "wepp_id", "Sediment Yield"]),
        pd.DataFrame(
            reaches,
            columns=[
                "year",
                "wepp_id",
                "Discharge Volume",
                "Sediment Yield",
                "Soil Loss",
            ],
        ),
    )


def main(case, native, out):
    geo = pd.read_csv(out / "network.csv", index_col="element")
    for name, other in [
        ("pw0.str", "pw0.str"),
        ("pw0.chn", "pw0.chn"),
        ("width.slp", "pw0.slp"),
    ]:
        assert (case / "runs" / name).read_bytes() == (
            native / "runs" / other
        ).read_bytes()
    root = case / "out/interchange"
    paths = [root / ("loss_pw0.all_years." + x + ".parquet") for x in ["hill", "chn"]]
    loss = native / "output/loss_pw0.txt"
    for f in [*paths, loss]:
        print(f.name, hashlib.sha256(f.read_bytes()).hexdigest())
    frame = geo[["length_m", "mean_slope"]].copy()
    for run, (h, c) in [
        ("F", native_tables(loss)),
        ("D10", list(map(pd.read_parquet, paths))),
    ]:
        for x, ids in [(h, range(1, 602)), (c, range(602, 917))]:
            np.testing.assert_array_equal(
                x.year, np.repeat(np.arange(1980, 2026), len(ids))
            )
            np.testing.assert_array_equal(x.wepp_id, np.tile(ids, 46))

        def total(x):
            return (
                x[x.year.between(1982, 1991)].groupby("wepp_id").sum(numeric_only=True)
            )

        hills = total(h)["Sediment Yield"] / 1000
        channels = total(c)
        mass = channels["Sediment Yield"]
        frame[run + "_water_Mm3"] = channels["Discharge Volume"] / 1e6
        frame[run + "_export_t"] = mass
        frame[run + "_parents_t"] = sum(
            geo[k].map(mass).fillna(0) for k in ("parent1", "parent2", "parent3")
        )
        frame[run + "_local_hills_t"] = sum(
            geo[k].map(hills).fillna(0) for k in ("hill_left", "hill_right", "hill_top")
        )
        frame[run + "_reported_loss_t"] = channels["Soil Loss"] / 1000
        frame[run + "_net_t"] = (
            mass - frame[run + "_parents_t"] - frame[run + "_local_hills_t"]
        )
        np.testing.assert_allclose(
            frame[run + "_net_t"].sum(), mass.at[916] - hills.sum()
        )
        if run == "F":
            daily = pd.read_csv(
                native / "daily.csv", index_col="date", parse_dates=True
            ).loc["1982":"1991"]
            np.testing.assert_allclose(
                mass.at[916], daily.export_kg.sum() / 1000, atol=0.5
            )
        else:
            daily = pd.read_csv(case / "out/sediment_budget.csv")
            daily = daily[daily.year.between(1982, 1991)]
            np.testing.assert_allclose(mass.at[916], daily.outlet_kg.sum() / 1000)
            np.testing.assert_allclose(daily.hills_kg.sum() / 1000, hills.sum())
            np.testing.assert_allclose(
                daily.detached_kg.sum() / 1000, frame[run + "_reported_loss_t"].sum()
            )
    upstream = [821]
    for element in upstream:
        upstream.extend(
            int(v) for v in geo.loc[element, ["parent1", "parent2", "parent3"]] if v > 0
        )
    assert len(upstream) == len(set(upstream)) == 218
    frame["upstream_of_821"] = frame.index.isin(upstream[1:])
    for run in ["F", "D10"]:
        subset = frame.loc[frame.upstream_of_821]
        np.testing.assert_allclose(
            subset[run + "_net_t"].sum() + subset[run + "_local_hills_t"].sum(),
            frame.at[821, run + "_parents_t"],
        )
    frame.to_csv(out / "annual.csv", float_format="%.12g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
