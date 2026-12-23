"""Partition the existing three calibrated histories by the deepest input horizon."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from study import DATES, EVENT, HERE, M3_MM, NAMES, ND, calendar, write

sys.path.insert(0, str(HERE.parent / "spring"))
from extract import COLUMNS, read

indices = DATES.get_indexer(ND)
cols = ["liquid", "lateral", "surface", "base", "deep", "et", "soil", "swe"]


def site(job):
    root, h = job
    rust = root / "P25/full"
    lines = (rust / f"distributed/runs/p{h}.sol").read_text().splitlines()
    horizons = [
        lines[i - 1].split()
        for i, s in enumerate(lines)
        if s.startswith("1 ") and len(s.split()) == 3
    ]
    beds = {
        float(s.split()[-1])
        for s in lines
        if s.startswith("1 ") and len(s.split()) == 3
    }
    assert len(beds) == 1
    assert len({(r[0], r[3]) for r in horizons}) == 1
    depth, ratio = map(float, (horizons[0][0], horizons[0][3]))
    assert (depth == 400 and ratio == 25) or (depth > 400 and ratio == 1)
    result = []
    for k in "FSD":
        a, areas = read(
            root if k == "F" else rust / NAMES[k], h, "native" if k == "F" else "s7"
        )
        if k == "F":
            area = areas
        assert len(areas) == len(horizons)
        np.testing.assert_allclose(area, areas, rtol=0, atol=0.1)
        result.append(
            np.column_stack(
                [a[indices, COLUMNS.index(c)] for c in cols]
                + [a[indices - 1, COLUMNS.index("soil")]]
            )
        )
    return (h, len(area), areas.sum(), depth, ratio, beds.pop()), np.stack(result)


def masks(q):
    return {
        "season": ND,
        "outside": ND[~q.obs20],
        "inside": ND[q.obs20],
        "outside_all": ND[~q.any20],
        "recent": ND[~q.obs20 & q.liquid_lag.le(2)],
        "lag7+": ND[~q.obs20 & q.liquid_lag.ge(7)],
        "case": EVENT,
        "peak": pd.DatetimeIndex(["2002-11-08"]),
    }


def main(root, dest):
    q, water = calendar(root)
    with ProcessPoolExecutor(4) as pool:
        result = list(pool.map(site, [(root, h) for h in range(1, 602)]))
    hills = pd.DataFrame(
        [r[0] for r in result],
        columns=["hill", "ofes", "area_m2", "input_depth_mm", "ratio", "bed_mm_h"],
    )
    assert hills.ofes.sum() == 2335
    details = []
    summaries = []
    shares = pd.DataFrame(index=ND)
    for mi, k in enumerate("FSD"):
        raw = np.stack([r[1][mi] for r in result])
        np.testing.assert_allclose(
            raw.sum(axis=0)[:, : len(cols)],
            water[k].loc[ND, cols].values * M3_MM,
            rtol=1e-10,
            atol=1e-7,
        )
        for field in ["liquid", "lateral"]:
            shares[k + "_" + field + "_shallow"] = (
                raw[hills.ratio.eq(25), :, cols.index(field)].sum(axis=0) / M3_MM
            )
        for label, days in masks(q).items():
            t = raw[:, ND.get_indexer(days)]
            v = pd.DataFrame(t.sum(axis=1), columns=cols + ["opening"])
            v["change"] = v.soil - v.opening
            v["opening"] /= len(days)
            v = v.drop(columns=["soil", "swe"])
            t = hills.join(v.add_suffix("_m3"))
            if label in ["outside", "peak"]:
                details.append(t.assign(model=k, period=label))
            for ratio, u in [*t.groupby("ratio"), ("sealed", t[t.bed_mm_h == 0])]:
                sums = u.filter(regex="_m3$").sum()
                summaries.append(
                    dict(
                        model=k,
                        period=label,
                        ratio=ratio,
                        hills=len(u),
                        days=len(days),
                        area_m2=u.area_m2.sum(),
                        active_hills=(u.lateral_m3 > 0).sum(),
                        lateral_pct=100 * sums.lateral_m3 / v.lateral.sum(),
                        liquid_pct=100 * sums.liquid_m3 / v.liquid.sum()
                        if v.liquid.sum()
                        else 0,
                        **sums,
                    )
                )
    write(pd.DataFrame(summaries), dest, "profiles")
    write(pd.concat(details), dest, "hills")
    shares.to_csv(dest / "shares.csv", index_label="date", float_format="%.12g")


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
