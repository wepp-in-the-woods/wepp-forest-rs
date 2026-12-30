"""Measure the matched hydraulic response on either side of the uniform K."""

from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from labels import export, prev, work


def read(i):
    result = {"hill": i}
    for model, path in [("C", prev), ("H", work)]:
        p = path / "C" / str(i) / "output/interchange"
        data = pq.read_table(
            p / f"H{i}.recharge.parquet", use_threads=False
        ).to_pandas()
        dates = pd.DatetimeIndex(data.date)
        assert dates.equals(pd.date_range("1980-01-01", "2003-12-31"))
        for short, col in [
            ("surface", "surface_m3"),
            ("lateral", "lateral_m3"),
            ("recharge", "bottom_drainage_m3"),
        ]:
            result[f"{model}_{short}"] = data[col][dates.year >= 1982].sum()
        cols = [
            "year",
            "julian",
            "ofe_id",
            "Area",
            "P",
            "frozwt",
            "ProfilePorosityCap",
            "SoilWaterTotal",
        ]
        d = pq.read_table(
            p / "H.wat.parquet", columns=cols, use_threads=False
        ).to_pandas()
        n = len(d) // len(dates)
        identity = d[["year", "julian", "ofe_id", "Area"]]
        if model == "C":
            frozen = identity
            prior = d
        else:
            assert identity.equals(frozen), i
            result["pore_max"] = (
                (d.ProfilePorosityCap - prior.ProfilePorosityCap).abs().max()
            )
            changed = []
            for j in np.flatnonzero(d.P != prior.P):
                changed.append(
                    {
                        "hill": i,
                        "ofe": d.ofe_id[j],
                        "date": dates[j // n],
                        "area": d.Area[j],
                        "C": prior.P[j],
                        "H": d.P[j],
                        "C_ice": prior.frozwt[j - n],
                        "H_ice": d.frozwt[j - n],
                    }
                )

            # Compare only the affected input totals at the f32 reporting scale.
            def totals(series, n=n):
                return series.to_numpy().reshape(-1, n).sum(axis=0)

            delta = totals(d.P - prior.P)
            scale = totals((d.P + prior.P).where(d.P != prior.P, 0))
            assert (abs(delta) <= np.finfo("float32").eps * scale).all()
        area = d.Area[:n].sum()
        result["area_m2"] = area
        stock = (d.Area * d.SoilWaterTotal).to_numpy().reshape(-1, n).sum(axis=1) / area
        for month in [9, 11]:
            result[f"{model}_month{month}"] = stock[
                (dates.month == month) & (dates.day == 30) & (dates.year >= 1982)
            ].mean()
    return result, changed


if __name__ == "__main__":
    with ThreadPoolExecutor(5) as pool:
        rows, changes = zip(*pool.map(read, range(1, 865)), strict=True)
        df = pd.DataFrame(rows)
        export(
            pd.DataFrame([v for changeset in changes for v in changeset]),
            "arrivals.csv",
        )
    k = pd.read_csv(work / "changes.csv").groupby("hill").new_bottom_mm_h.first()
    df["map_mm_h"] = df.hill.map(k)
    assert df.map_mm_h.notna().all()
    print(
        "Max daily capacity difference",
        df.pore_max.max(),
        df.loc[df.pore_max.idxmax(), "hill"],
    )
    summary = []
    for label, group in [
        ("lower", df[df.map_mm_h < 0.1]),
        ("higher", df[df.map_mm_h > 0.1]),
        ("all", df),
    ]:
        for field in ["surface", "lateral", "recharge", "month9", "month11"]:
            scale = 1 if field.startswith("month") else 1000 / (22 * group.area_m2)
            c = group["C_" + field] * scale
            h = group["H_" + field] * scale

            def m(x, weights=group.area_m2):
                return np.average(x, weights=weights)

            summary.append(
                {
                    "group": label,
                    "quantity": field,
                    "n": len(group),
                    "area_m2": group.area_m2.sum(),
                    "C": m(c),
                    "H": m(h),
                    "change": m(h - c),
                    "more": (h > c).sum(),
                    "less": (h < c).sum(),
                }
            )
    t = pd.DataFrame(summary)
    export(t, "groups.csv")
    print(t.round(3).to_string(index=False))
