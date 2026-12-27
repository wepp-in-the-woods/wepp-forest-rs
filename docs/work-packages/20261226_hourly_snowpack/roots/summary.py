"""Use fixed areas, calendar months, and paired annual endpoints throughout."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from extract import ARMS, MAPS


def panel(work, b, case):
    home = work / b / case
    audit = []
    parts = []
    for h in MAPS.loc[MAPS.basin == b, "hill"].unique():
        meta = pd.read_csv(home / f"{h}.csv")
        audit.append(meta)
        data = pd.read_parquet(home / f"{h}.parquet")
        if h == 1:
            cols = [c for c in data if not c[-1].isdigit()]
        parts.append(data[cols] * meta.area_m2.sum())
    meta = pd.concat(audit, ignore_index=True)
    return sum(parts) / meta.area_m2.sum(), meta


def years(x, last):
    t = x.loc["1982" : str(last)]
    month = t.resample("ME").last()
    year = month.index.year
    stocks = month.deep.to_numpy().reshape(-1, 12)
    y = pd.DataFrame(
        stocks, columns=[f"m{i}" for i in range(1, 13)], index=year.unique()
    )
    y["jun_sep_loss"] = y.m6 - y.m9
    y["sep_dec_gain"] = y.m12 - y.m9
    y["sep_ice"] = month.deep_ice[month.index.month == 9].to_numpy()
    y["capacity"] = month.deep_capacity[month.index.month == 9].to_numpy()
    y["fc"] = month.deep_fc[month.index.month == 9].to_numpy()
    s = t[t.index.month.isin([7, 8, 9])]
    for key in ["liquid", "uptake", "deep_target", "deep_uptake", "et", "delivery"]:
        y[f"jas_{key}"] = s[key].groupby(s.index.year).sum()
    for key in ["liquid", "et", "seepage", "surface", "lateral", "base", "delivery"]:
        y["annual_" + key] = t[key].groupby(t.index.year).sum()
    return y.rename_axis("year")


def events(x, basin):
    rows = []
    spans = (
        [("1994-10-26", 2), ("1994-10-27", 1), ("1999-11-25", 1)]
        if basin == "cedar"
        else [("1997-01-01", 1)]
    )
    for date, days in spans:
        w = x.loc[date:].iloc[:days]
        row = {"start": date, "days": days}
        for col in ["storage", "deep", "swe"]:
            row["opening_" + col] = x[col].shift().loc[date]
            row["change_" + col] = w[col].iloc[-1] - row["opening_" + col]
        row.update(
            w[
                [
                    "liquid",
                    "uptake",
                    "deep_uptake",
                    "et",
                    "seepage",
                    "surface",
                    "lateral",
                    "base",
                    "delivery",
                ]
            ]
            .sum()
            .to_dict()
        )
        rows.append(row)
    return pd.DataFrame(rows).set_index("start")


def main(prior, work, out):
    audit = []
    seasons = {}
    storms = {}
    layers = {}
    for b, last in [("cedar", 2002), ("blackwood", 2025)]:
        for case in ARMS:
            x, m = panel(work, b, case)
            audit.append(m)
            if case.endswith("prepared"):
                path = prior / "daily" / b / (case[0] + "-same")
                original = pd.read_parquet(path / "land.parquet")
                for name in ["liquid", "delivery", "surface", "lateral", "et", "swe"]:
                    np.testing.assert_allclose(
                        x[name], original[name], rtol=1e-8, atol=1e-8
                    )
                hashes = pd.read_csv(path / "audit.csv").set_index("hill").pass_sha256
                assert m.hill.map(hashes).eq(m.pass_sha256).all()
            units = {"panel": x}
            if b == "cedar":
                hill = pd.read_parquet(work / b / case / "1.parquet")
                units["hill1"] = hill
                layers[case] = (
                    hill.loc["1994"]
                    .resample("ME")
                    .agg(
                        {
                            k: "sum"
                            if k.startswith("u")
                            or k
                            in ["demand", "deep_uptake", "deep_target", "et", "liquid"]
                            else "last"
                            for k in hill
                            if k.startswith(("w", "u", "ice"))
                            or k
                            in [
                                "deep",
                                "demand",
                                "deep_uptake",
                                "deep_target",
                                "et",
                                "liquid",
                            ]
                        }
                    )
                )
            for unit, y in units.items():
                seasons[b, unit, case] = years(y, last)
                storms[b, unit, case] = events(y, b)
    a = pd.concat(audit)
    assert len(a) == 4 * len(MAPS)
    print(a.groupby(["basin", "case"])[["stock_gap_mm", "draw_gap_mm"]].max())
    a.to_csv(out / "audit.csv", index=False, float_format="%.10g")
    for name, frames, idx in [("years", seasons, "year"), ("events", storms, "start")]:
        pd.concat(frames, names=["basin", "unit", "case", idx]).to_csv(
            out / f"{name}.csv", float_format="%.10g"
        )
    pd.concat(layers, names=["case", "month_end"]).to_csv(
        out / "layers.csv", float_format="%.10g"
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
