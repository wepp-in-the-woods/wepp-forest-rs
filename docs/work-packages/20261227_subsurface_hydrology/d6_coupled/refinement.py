"""Compare spatial increments at fixed surface counts and integration rates."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "d6"))

import pandas as pd
from results import save
from run import CASES


def main(w):
    inventory = pd.read_csv(w / "records.csv").set_index(["basin", "hill", "grid"])
    rows = []
    for b, h in CASES:
        if h == 61:
            continue
        pairs = [("equal", "halfequal"), ("flux", "half"), ("clock", "halfclock")]
        if b == "cedar":
            pairs.extend([("strip", "halfstrip"), ("halfstrip", "quarter")])

        def sample(g, b=b, h=h):
            file = w / g / b / str(h) / "D/candidate/daily.parquet"
            return pd.read_parquet(file).loc[
                "1982" : "2002" if b == "cedar" else "2025"
            ]

        for coarse, fine in pairs:
            ca, fa = [inventory.loc[(b, h, g)] for g in (coarse, fine)]
            assert (
                ca.strips == fa.strips
                and ca.steps == fa.steps
                and ca["columns"] * 2 == fa["columns"]
            )
            a, f = sample(coarse), sample(fine)
            assert a.index.equals(f.index)
            for key in ["surface", "lateral", "et", "base", "delivery", "basal", "peak"]:
                d = a[key] - f[key]
                date = d.abs().idxmax()
                annual = [x[key].groupby(x.index.year) for x in [a, f]]
                ay, fy = [g.max() if key == "peak" else g.sum() for g in annual]
                rows.append(
                    {
                        "basin": b,
                        "hill": h,
                        "coarse": coarse,
                        "fine": fine,
                        "field": key,
                        "strips": ca.strips,
                        "steps": ca.steps,
                        "mean_coarse": ay.mean(),
                        "mean_fine": fy.mean(),
                        "annual_delta": (ay - fy).mean(),
                        "annual_abs": (ay - fy).abs().mean(),
                        "daily_abs": d.abs().mean(),
                        "worst": date.date() if d[date] else None,
                        "value_coarse": a.at[date, key],
                        "value_fine": f.at[date, key],
                        "gap": d[date],
                    }
                )
    save(pd.DataFrame(rows), w / "refinement.csv")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
