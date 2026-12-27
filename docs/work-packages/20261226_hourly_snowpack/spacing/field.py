"""How broadly distributed is the response across archived real hillslopes?"""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from planes import ARMS, BASINS, HERE
from summary import events


def geometry(path, meta):
    tokens = iter(path.read_text().replace(",", " ").split())
    assert next(tokens) == "97.5" and int(next(tokens)) == len(meta)
    next(tokens)
    width = float(next(tokens))
    length = 0.0
    for area in meta.area_m2:
        n = int(next(tokens))
        dx = float(next(tokens))
        length += dx
        assert np.isclose(width * dx, area, rtol=1e-4)
        pairs = np.array([[float(next(tokens)), float(next(tokens))] for _ in range(n)])
    assert next(tokens, None) is None
    x, y = pairs.T
    return {
        "width": width,
        "length": length,
        "terminal_length": dx,
        "terminal_grade": np.sum((y[1:] + y[:-1]) * np.diff(x) / 2) / x[-1],
    }


def main(kcb, archive, out):
    prior = pd.read_csv(HERE.parent / "drainage/events.csv")
    audit = pd.read_csv(HERE.parent / "drainage/passes.csv")
    results = []
    for b in BASINS:
        for m in "DS":
            subset = audit[audit["mode"] == m]
            subset = subset[subset.basin == b]
            ids = sorted(subset.hill.unique())
            for h in ids:
                for arm in ARMS:
                    src = (
                        kcb / b / f"{m}-source-{80 if b == 'cedar' else 95}"
                        if arm == "control"
                        else archive / b / f"{m}-{arm}"
                    )
                    meta = pd.read_csv(src / f"{h}.csv")
                    entry = subset[(subset.hill == h) & (subset.arm == arm)]
                    assert (meta.pass_sha256 == entry.sha256.item()).all()
                    x = pd.read_parquet(src / f"{h}.parquet")
                    geo = geometry(src / f"runs/p{h}.slp", meta)
                    for start, ev in events(x, b).iterrows():
                        if start == "1994-10-27":
                            continue
                        results.append(
                            dict(
                                basin=b,
                                mode=m,
                                arm=arm,
                                hill=h,
                                start=start,
                                n=len(meta),
                                area=meta.area_m2.sum(),
                                depth=meta.depth_mm.iloc[-1],
                                **geo,
                                **ev[
                                    [
                                        "opening_deep",
                                        "surface",
                                        "lateral",
                                        "base",
                                        "delivery",
                                    ]
                                ].to_dict(),
                            )
                        )
    data = pd.DataFrame(results)
    data["geometry"] = (
        data.terminal_grade / np.hypot(1, data.terminal_grade) / data.length
    )
    data["transmission_m2"] = data.lateral / 1000 / data.geometry
    keys = ["basin", "mode", "start", "hill"]
    d = data.set_index(keys)
    for f in ["lateral", "surface", "delivery", "opening_deep", "transmission_m2"]:
        data[f + "_change"] = (
            d[f].values - d.loc[d.arm == "control", f].reindex(d.index).values
        )
    totals = []
    for (b, m, arm, start), g in data.groupby(["basin", "mode", "arm", "start"]):
        x = prior[
            (prior.basin == b)
            & (prior["mode"] == m)
            & (prior.arm == arm)
            & (prior.start == start)
        ]
        wt = g.area / g.area.sum()
        for f in ["surface", "lateral", "base", "delivery"]:
            np.testing.assert_allclose((g[f] * wt).sum(), x[f].item(), rtol=1e-8)
        if arm == "control":
            continue
        delta = g.delivery_change
        flow = delta * wt
        top = flow.abs().idxmax()
        correlations = {}
        for name in ["geometry", "depth", "terminal_grade", "length", "n"]:
            if g[name].nunique() > 1:
                correlations["rank_" + name] = g[name].rank().corr(delta.rank())
        totals.append(
            {
                "basin": b,
                "mode": m,
                "arm": arm,
                "start": start,
                "hills": len(g),
                "positive": (delta > 0).sum(),
                "positive_area": wt[delta > 0].sum(),
                "median": delta.median(),
                "change": flow.sum(),
                "gain": flow.clip(lower=0).sum(),
                "loss": flow.clip(upper=0).sum(),
                "largest_hill": g.loc[top, "hill"],
                "largest": flow[top],
                "top3_abs": flow.abs().nlargest(3).sum() / flow.abs().sum(),
                **correlations,
                "rank_lateral": g.geometry.rank().corr(g.lateral_change.rank()),
                "q25_m2": g.transmission_m2_change.quantile(0.25),
                "q50_m2": g.transmission_m2_change.median(),
                "q75_m2": g.transmission_m2_change.quantile(0.75),
                "n_depths": g.depth.nunique(),
                "n_lengths": g.length.nunique(),
            }
        )
    data.to_csv(out / "hills.csv", index=False, float_format="%.10g")
    pd.DataFrame(totals).to_csv(
        out / "concentration.csv", index=False, float_format="%.10g"
    )


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
