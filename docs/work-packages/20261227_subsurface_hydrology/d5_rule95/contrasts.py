"""Preserve the absolute and signed scales of differences, including cancellations."""

import sys
from pathlib import Path

import pandas as pd
from reduce import FIELDS, HILLS, WAVES
from run import D1, DECK, digest


def check_inputs():
    files = D1.parent / "files.sha256"
    assert (
        digest(files)
        == "f457b53f661d60001ce9212a5a18a20036251ab7b8da0f9b6c5bbdb6daa42c49"
    )
    hashes = {line[66:]: line[:64] for line in files.read_text().splitlines()}
    for b, hills in HILLS.items():
        for m in "DS":
            root = DECK / b / f"{m}-room/runs"
            names = ["frost.txt", "gwcoeff.txt", "pmetpara.txt"]
            names.extend(
                f"p{h}.{ext}"
                for h in hills
                for ext in ("run.toml", "cli", "man", "sol", "slp")
            )
            for name in names:
                path = root / name
                assert hashes[str(path)] == digest(path), path


def stats(delta, **meta):
    for field in FIELDS:
        x = delta[field]
        assert x.notna().all()
        worst = x.abs().idxmax()
        yield dict(
            **meta,
            field=field,
            years=len(x),
            signed=x.mean(),
            mean_abs=x.abs().mean(),
            p95_abs=x.abs().quantile(0.95),
            maximum_abs=x.abs().max(),
            worst_year=worst[-1] if isinstance(worst, tuple) else worst,
            worst_unit=worst[0] if isinstance(worst, tuple) else None,
            worst_change=x[worst],
        )


def fields(work):
    m = pd.read_csv(work / "hills-manifest.csv")
    assert len(m) == 72
    eps = m[m.rule.isin(["stock", "low", "high"])].groupby(["mode", "basin", "unit"])
    assert len(eps) == 12 and (eps.size() == 3).all()
    assert eps[["pass", "wat", "hbp"]].nunique().eq(1).all().all()
    years = (
        pd.read_csv(work / "hills-years.csv")
        .set_index(["basin", "mode", "rule", "unit", "year"])
        .sort_index()
    )
    for b in HILLS:
        for m in "DS":
            stock = years.loc[b, m, "stock"]
            assert len(stock) == 3 * (44 if b == "blackwood" else 21)
            for rule in WAVES[1:]:
                other = years.loc[b, m, rule]
                assert stock.index.equals(other.index)
                yield from stats(other - stock, basin=b, mode=m, rule=rule)


def grids(work):
    years = (
        pd.read_csv(work / "planes-years.csv")
        .drop(columns="mode")
        .set_index(["basin", "rule", "unit", "year"])
        .sort_index()
    )
    for b in HILLS:
        for n in [20, 40]:
            increments = {}
            for c in WAVES:
                increments[c] = years.loc[b, c, n] - years.loc[b, c, 2 * n]
            increments["interaction"] = increments["stock"] - increments["power"]
            for c, x in increments.items():
                assert len(x) == (44 if b == "blackwood" else 21)
                yield from stats(x, basin=b, coarse_m=80 // n, fine_m=40 // n, rule=c)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    check_inputs()
    for name, calc in [("hills", fields), ("planes", grids)]:
        pd.DataFrame(calc(root)).to_csv(
            root / f"{name}-summary.csv", index=False, float_format="%.10g"
        )
