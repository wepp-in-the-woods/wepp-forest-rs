"""Assemble the historical schedule trial from intact 1980–2025 hillslope runs."""

import argparse
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SPRING = HERE.parent / "spring"
sys.path.insert(0, str(SPRING))
from extract import COLUMNS, DATES, read
from standard import digest
from study import FACT, PASS, SITES, center

MODES = ["F", "H", "S", "D"]
SCORED = DATES[DATES.year >= 1982]


def load(job):
    control, trial, h = job
    start = control / "full/standard"
    case = trial / "full/standard"
    deck = f"runs/p{h}.run.toml"
    assert digest(start / deck) == digest(case / deck)
    a, areas = read(case, h, "s7")
    assert len(areas) == SITES["size"].at[h]
    return h, a, digest(case / f"output/H{h}.hbp")


def collect(control, trial, out, workers):
    case = trial / "full/standard"
    start = control / "full/standard"
    assert {p.name for p in (case / "runs").iterdir()} == {
        p.name for p in (start / "runs").iterdir()
    }
    for path in (case / "runs").iterdir():
        assert digest(path) == digest(start / "runs" / path.name)
    assert digest(trial / "full/model") == (case / "model.sha256").read_text().strip()
    data = pd.read_csv(case / "passes.csv").set_index("hill").sort_index()
    assert data.index.tolist() == list(range(1, 602))
    prior = pd.read_csv(SPRING / "standard-passes.csv").set_index("hill").sort_index()
    assert (data.deck_sha256 == prior.deck_sha256).all()
    data["corrected_sha256"] = prior.hbp_sha256
    a = np.zeros((len(DATES), len(COLUMNS)))
    with ProcessPoolExecutor(workers) as pool:
        for h, x, sha in pool.map(load, ((control, trial, h) for h in data.index)):
            assert data.at[h, "hbp_sha256"] == sha
            a += x
    data.drop(columns="seconds").to_csv(out / "passes.csv")
    prior = np.load(control / "full/totals.npz")
    np.savez(trial / "totals.npz", H=a, **prior)


def water(trial):
    r = np.load(trial / "totals.npz")
    result = {}
    for m in MODES:
        z = pd.DataFrame(r[m], index=DATES, columns=COLUMNS) / FACT
        z["supply"] = z[PASS].sum(axis=1)
        z["soil_gain"] = z.soil.diff()
        z["swe_gain"] = z.swe.diff()
        result[m] = z
    return result


def summarize(trial, out):
    t = water(trial)
    months = []
    seasons = []
    for m, z in t.items():
        x = z.loc[SCORED]
        for month, r in x.groupby(x.index.month):
            closing = r.groupby(r.index.year).last()
            row = {
                "model": m,
                "month": month,
                "soil_mm": closing.soil.mean(),
                "swe_mm": closing.swe.mean(),
            }
            for field in [
                "precip",
                "liquid",
                "supply",
                "soil_gain",
                "swe_gain",
                "surface",
                "lateral",
                "base",
                "et",
                "deep",
            ]:
                row[field + "_mm"] = r[field].sum() / 44
            months.append(row)
        for yr in range(1982, 2026):
            winter = z.loc[f"{yr - 1}-10-01" : f"{yr}-03-31"]
            spring = z.loc[f"{yr}-04-01" : f"{yr}-07-31"]
            assert len(spring) == 122
            row = {
                "model": m,
                "year": yr,
                "march_swe_mm": winter.swe.iloc[-1],
                "march_soil_mm": winter.soil.iloc[-1],
                "may_swe_mm": spring.swe.iloc[60],
                "liquid_center_d": center(spring.liquid),
                "supply_center_d": center(spring.supply),
            }
            for period, days in [
                ("oct_mar", winter),
                ("apr_may", spring.iloc[:61]),
                ("jun_jul", spring.iloc[61:]),
            ]:
                for field in [
                    "precip",
                    "liquid",
                    "surface",
                    "lateral",
                    "base",
                    "supply",
                    "soil_gain",
                    "swe_gain",
                ]:
                    row[period + "_" + field + "_mm"] = days[field].sum()
            seasons.append(row)
    pd.DataFrame(months).to_csv(
        out / "monthly-water.csv", float_format="%.12g", index=False
    )
    df = pd.DataFrame(seasons)
    df.to_csv(out / "seasons.csv", float_format="%.12g", index=False)
    print(df.groupby("model").mean().T.round(4).to_string())
    for m in MODES:
        x = t[m]
        print(
            m,
            "1980–2025 precip mm",
            x.precip.sum(),
            "rain+melt mm",
            x.liquid.sum(),
            "delivery mm",
            x.supply.sum(),
            "end SWE mm",
            x.swe.iloc[-1],
        )


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("control", type=Path)
    ap.add_argument("trial", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()
    collect(args.control, args.trial, args.out, args.workers)
    summarize(args.trial, args.out)
