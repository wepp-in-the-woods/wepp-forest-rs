"""Check complete decks, HBP and all OFE histories before aggregating the trial water."""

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
from study import FACT, PASS, SITES

RATIOS = {"K1": 1, "K25": 25, "D25": 25}
TRIALS = ["U", "B", "UB", *RATIOS]
MODELS = ["F", "S", "D", *TRIALS]
SCORED = DATES[DATES.year >= 1982]


def solver(mode):
    return "distributed" if mode == "D25" else "standard"


def single(job):
    run, i = job
    data, area = read(run, i, "s7")
    assert len(area) == SITES["size"].at[i]
    return i, data, digest(run / f"output/H{i}.hbp")


def assemble(work, control, mode, workers):
    root = work / mode
    run = root / "full" / solver(mode)
    base = control / "full" / solver(mode)
    if mode in RATIOS:
        assert digest(root / "full/model") == digest(control / "full/model")
    assert digest(root / "full/model") == (run / "model.sha256").read_text().strip()
    inputs = {p.name for p in (base / "runs").iterdir()}
    assert inputs == {p.name for p in (run / "runs").iterdir()}
    changed = []
    for f in sorted(inputs):
        r = run / "runs" / f
        o = base / "runs" / f
        if r.read_bytes() == o.read_bytes():
            continue
        assert mode in RATIOS and f[1:-4].isdigit() and f.endswith(".sol")
        old = o.read_bytes().split()
        new = r.read_bytes().split()
        diff = [(x, y) for x, y in zip(old, new, strict=True) if x != y]
        assert set(diff) == {(b"10.0", str(float(RATIOS[mode])).encode())}
        changed.append(len(diff))
    assert sum(changed) == (6901 if mode in RATIOS else 0)
    df = pd.read_csv(run / "passes.csv").set_index("hill").sort_index()
    assert df.index.tolist() == list(range(1, 602))
    prior = (
        pd.read_csv(SPRING / f"{solver(mode)}-passes.csv")
        .set_index("hill")
        .sort_index()
    )
    assert (df.deck_sha256 == prior.deck_sha256).all()
    total = np.zeros((len(DATES), len(COLUMNS)))
    sample = []
    with ProcessPoolExecutor(workers) as pool:
        for i, data, sha in pool.map(single, ((run, i) for i in df.index)):
            assert df.at[i, "hbp_sha256"] == sha
            total += data
            at = DATES.get_loc("2005-05-19")
            sample.append(
                [
                    mode,
                    i,
                    sha,
                    digest(run / f"runs/p{i}.sol"),
                    *data[at, :4],
                    data[at, 5],
                    data[at, 6],
                    data[at - 1, 11],
                    data[at, 11],
                ]
            )
    np.save(root / "total.npy", total)
    pd.DataFrame(
        sample,
        columns=[
            "mode",
            "hill",
            "pass_sha256",
            "soil_sha256",
            "surface_m3",
            "lateral_m3",
            "tile_m3",
            "base_m3",
            "precip_m3",
            "liquid_m3",
            "opening_soil_m3",
            "closing_soil_m3",
        ],
    ).to_csv(root / "hills.csv", index=False, float_format="%.12g")
    print(mode, len(df), len(changed), sum(changed), flush=True)


def histories(work, control, models):
    prev = np.load(control / "full/totals.npz")
    result = {}
    for k in models:
        z = (
            pd.DataFrame(
                prev[k] if k in prev else np.load(work / k / "total.npy"),
                index=DATES,
                columns=COLUMNS,
            )
            / FACT
        )
        z["supply"] = z[PASS].sum(axis=1)
        z["gain"] = z.soil.diff()
        result[k] = z.loc[SCORED]
    return result


def water(work, control, models, out):
    frames = histories(work, control, models)
    months = []
    metrics = []
    for k, z in frames.items():
        for m, g in z.groupby(z.index.month):
            months.append(
                dict(
                    model=k,
                    month=m,
                    **{
                        c + "_mm": g[c].sum() / 44
                        for c in [
                            "surface",
                            "lateral",
                            "liquid",
                            "base",
                            "supply",
                            "gain",
                            "et",
                            "deep",
                        ]
                    },
                    closing_soil_mm=g.groupby(g.index.year).soil.last().mean(),
                )
            )
        for name, v, n in [
            ("annual", z, 44),
            ("Apr-May", z[z.index.month.isin([4, 5])], 44),
            ("Jun-Jul", z[z.index.month.isin([6, 7])], 44),
            ("Apr-Jul", z[z.index.month.isin([4, 5, 6, 7])], 44),
            ("May19", z.loc[["2005-05-19"]], 1),
            ("May16-22", z.loc["2005-05-16":"2005-05-22"], 1),
        ]:
            opening = z.soil.shift().loc[v.groupby(v.index.year).head(1).index]
            row = dict(
                period=name,
                model=k,
                opening_soil_mm=opening.mean() if name != "annual" else None,
                **{
                    c + "_mm": v[c].sum() / n
                    for c in [
                        "surface",
                        "lateral",
                        "base",
                        "liquid",
                        "supply",
                        "gain",
                        "et",
                        "deep",
                    ]
                },
            )
            metrics.append(row)
    df = pd.DataFrame(metrics)
    print(
        df[df.period.isin(["Apr-Jul", "May19", "annual"])]
        .round(3)
        .to_string(index=False)
    )
    df.to_csv(out / "water.csv", index=False, float_format="%.12g")
    pd.DataFrame(months).to_csv(out / "months.csv", index=False, float_format="%.12g")
    inventory = []
    for m in models:
        if m in TRIALS:
            source = work / m / "hills.csv"
            assert source.resolve() != (out / "hills.csv").resolve()
            rows = pd.read_csv(source)
            assert rows["mode"].eq(m).all() and rows.hill.tolist() == list(
                range(1, 602)
            )
            inventory.append(rows)
    pd.concat(inventory).to_csv(out / "hills.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("control", type=Path)
    ap.add_argument("out", type=Path)
    ap.add_argument("--trials", nargs="+", choices=TRIALS, default=TRIALS)
    ap.add_argument("--workers", type=int, default=5)
    args = ap.parse_args()
    for mode in args.trials:
        assemble(args.work, args.control, mode, args.workers)
    water(args.work, args.control, ["F", "S", "D", *args.trials], args.out)
