"""Compare the divide-only intervention to the same ten archived histories."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from edge import TRIALS
from replay import ARC, DIA, HERE
from results import load, save


def event_days():
    pair = []
    for g in ["quarter", "eighth"]:
        p = DIA / g / "cedar/381/D/candidate/daily.parquet"
        a = pd.read_parquet(p).loc["1982":"2002"]
        pair.append(a)
    q, e = pair
    mask = (q.surface > 0) | (e.surface > 0)
    assert mask.sum() == 9
    x = pd.DataFrame(
        {
            "quarter": q.surface,
            "eighth": e.surface,
            "input": e.rain_melt,
            "input_gap": e.rain_melt - q.rain_melt,
            "swe": e.swe,
            "swe_gap": e.swe - q.swe,
            "prior_stock_gap": (e.stock - q.stock).shift(),
            "stock_gap": e.stock - q.stock,
        }
    )
    save(x[mask].rename_axis("date").reset_index(), HERE / "wet_days.csv")


def average(w):
    runs = []
    years = []
    terms = ["rain_melt", "surface", "lateral", "basal", "base", "et", "delivery"]
    for hill, n in [(381, 5), (681, 6)]:
        for g in TRIALS:
            rel = Path(g) / "cedar" / str(hill) / "D/candidate"
            p = w / rel
            assert (p / "exit").read_text().strip() == "0"
            stats = load(p)
            count = sum(
                int(line.split(",")[2])
                for line in (p / "err").read_text().splitlines()
                if line.startswith("GRID,")
            )
            assert count == n * (2 if g in ("flux", "half") else 4)
            for mode, root in [("flux", ARC), ("reflected", w)]:
                path = root / rel
                df = pd.read_parquet(path / "daily.parquet").loc["1982":"2002"]
                baseline = pd.read_parquet(ARC / rel / "daily.parquet").loc[
                    "1982":"2002"
                ]
                diff = df.surface - baseline.surface
                idx = diff.abs().idxmax()
                soil = pd.read_parquet(
                    path / f"hills/{hill}/interchange/H.wat.parquet",
                    columns=["year", "OFE", "Dp", "Area", "SubRIn"],
                )
                soil = soil[soil.year.between(1982, 2002)]
                assert (
                    soil.Area.nunique() == 1
                    and (soil.loc[soil.OFE == 1, "SubRIn"] == 0).all()
                )
                cols = stats["columns"]
                assert len(soil) == len(df) * cols and cols % n == 0
                factors = cols // n
                assert np.array_equal(
                    soil.OFE, np.tile(np.arange(1, cols + 1), len(df))
                )
                cohort = df[terms].groupby(df.index.year).sum()
                crest = soil.loc[soil.OFE <= factors].groupby("year").Dp.sum() / factors
                np.testing.assert_allclose(
                    cohort.basal,
                    soil.groupby("year").Dp.sum() / cols,
                    rtol=2 * np.finfo("f").eps,
                )
                cohort["crest"] = crest / n
                names = {
                    "hill": hill,
                    "grid": g,
                    "mode": mode,
                    "steps": stats["steps"],
                    "columns": cols,
                }
                years.append(cohort.rename_axis("year").reset_index().assign(**names))
                runs.append(
                    dict(
                        **names,
                        **cohort.mean().to_dict(),
                        surface_days=(df.surface > 0).sum(),
                        peak_mm_h=df.peak.max(),
                        max_day=df.surface.max(),
                        largest_change=diff[idx],
                        date=str(idx.date()),
                        worst_input=(df.rain_melt - baseline.rain_melt).abs().max(),
                        basal_total=df.basal.sum(),
                        delivery_total=df.delivery.sum(),
                    )
                )
    runs = pd.DataFrame(runs)
    years = pd.concat(years, ignore_index=True)
    pairs = []
    for (hill, mode), table in years.groupby(["hill", "mode"]):
        z = table.set_index(["grid", "year"])[terms + ["crest"]]
        for coarse, fine in [
            ("flux", "half"),
            ("strip", "halfstrip"),
            ("halfstrip", "quarter"),
        ]:
            diff = z.loc[coarse] - z.loc[fine]
            pairs.append(
                dict(
                    hill=hill,
                    mode=mode,
                    coarse=coarse,
                    fine=fine,
                    **diff[terms + ["crest"]].mean().to_dict(),
                    positive_years=(diff.basal > 0).sum(),
                )
            )
    save(runs, HERE / "profiles.csv")
    save(years, HERE / "years.csv")
    save(pd.DataFrame(pairs), HERE / "pairs.csv")
    print(pd.DataFrame(pairs).round(3).to_string())


if __name__ == "__main__":
    event_days()
    average(Path(sys.argv[1]).resolve())
