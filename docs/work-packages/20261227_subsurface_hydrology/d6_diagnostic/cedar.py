"""Locate basal loss in fixed physical bands and test spacing contraction."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from replay import ARC, case
from results import load, save


def main(w):
    records = []
    series = []
    comparisons = []
    bands = []
    for hill, n in [(381, 5), (681, 6)]:
        trials = {}
        for name, root, trial, factor in [
            ("equal", ARC, "equal", 1),
            ("halfequal", ARC, "halfequal", 2),
            ("one", ARC, "flux", 1),
            ("half", ARC, "half", 2),
            ("strip", ARC, "strip", 1),
            ("halfstrip", ARC, "halfstrip", 2),
            ("quarter", ARC, "quarter", 4),
            ("quarter8", w, "quarter", 4),
            ("eighth", w, "eighth", 8),
        ]:
            p = case(root, trial, "cedar", hill)
            strips = sum(
                int(r.split(",")[2])
                for r in (p / "err").read_text().splitlines()
                if r.startswith("GRID,")
            )
            if root == w:
                assert (p / "exit").read_text().strip() == "0"
                rec = load(p)
                records.append(dict(**rec, strips=strips))
                assert rec["columns"] == n * factor and strips == 8 * n
            df = pd.read_parquet(p / "daily.parquet").loc["1982":"2002"]
            data = pd.read_parquet(
                p / f"hills/{hill}/interchange/H.wat.parquet",
                columns=[
                    "year",
                    "julian",
                    "OFE",
                    "Area",
                    "Dp",
                    "SoilWaterTotal",
                    "RM",
                    "latqcc",
                    "SubRIn",
                    "frozwt",
                ],
            )
            a = data.query("1982<=year<=2002").copy()
            assert a.Area.nunique() == 1 and len(a) == n * factor * len(df)
            assert np.array_equal(a.OFE, np.tile(np.arange(1, n * factor + 1), len(df)))
            top = a.OFE == 1
            assert (a.SubRIn[top] == 0).all()
            a["band"] = 1 + (a.OFE - 1) // factor
            yr = (
                df[
                    [
                        "rain_melt",
                        "et",
                        "lateral",
                        "base",
                        "basal",
                        "surface",
                        "delivery",
                    ]
                ]
                .groupby(df.index.year)
                .sum()
            )
            for year, v in yr.iterrows():
                series.append(dict(hill=hill, trial=name, year=year, **v.to_dict()))
            band = a.groupby("band")
            out = band.Dp.sum() / (21 * factor)
            np.testing.assert_allclose(out.mean(), yr.basal.mean(), rtol=1e-7)
            for j, x in out.items():
                bands.append(
                    {
                        "hill": hill,
                        "trial": name,
                        "band": j,
                        "basal": x,
                        "mean_stock": band.SoilWaterTotal.mean()[j],
                        "mean_ice": band.frozwt.mean()[j],
                        "annual_input": band.RM.sum()[j] / (factor * 21),
                    }
                )
            trials[name] = (yr, out, df, strips)
        for lo, hi in [
            ("equal", "halfequal"),
            ("one", "half"),
            ("strip", "halfstrip"),
            ("halfstrip", "quarter"),
            ("quarter", "quarter8"),
            ("quarter8", "eighth"),
        ]:
            a, old, x, s = trials[lo]
            b, new, y, t = trials[hi]
            assert (s == t) == (lo != "quarter")
            d = a - b
            daily = x.basal - y.basal
            i = daily.abs().idxmax()
            delta = old - new
            comparisons.append(
                dict(
                    hill=hill,
                    coarse=lo,
                    fine=hi,
                    **d.mean().to_dict(),
                    fine_surface_days=int((y.surface > 0).sum()),
                    fine_max_surface=y.surface.max(),
                    fine_max_date=y.surface.idxmax().date()
                    if y.surface.max() > 0
                    else None,
                    max_input_gap=(x.rain_melt - y.rain_melt).abs().max(),
                    higher_basal=int((d.basal > 0).sum()),
                    higher_base=int((d.base > 0).sum()),
                    first_band=delta.iloc[0] / n,
                    first_share=delta.iloc[0] / delta.sum() if delta.sum() else None,
                    positive_bands=(delta > 0).sum(),
                    worst_day=i.date() if daily[i] else None,
                    worst_gap=daily[i],
                    basal_total=daily.sum(),
                    first_day=daily[daily != 0].index.min(),
                )
            )
    for name, rows in [
        ("cedar_runs", records),
        ("cedar_bands", bands),
        ("cedar_years", series),
        ("cedar_changes", comparisons),
    ]:
        save(pd.DataFrame(rows), w / (name + ".csv"))


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
