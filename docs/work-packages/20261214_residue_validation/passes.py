"""Pair daily outlet passes by hillslope, channel element and calendar date."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

work = Path(sys.argv[1])
out = Path(sys.argv[2])
results = []
for site, n, end in [
    ("cedar", 864, 2003),
    ("10336660", 586, 1992),
    ("14139800", 783, 1986),
]:
    c, e = [work / f"{site}_{m}" for m in ("current", "even")]
    dates = pd.date_range("1980-01-01", f"{end}-12-31")
    cols = ["surface_m3", "lateral_m3", "baseflow_m3", "sediment_kg"]
    ids = ["year", "day", "element", "hill"]
    seen = set()
    pairs = [
        pd.read_csv(root / "pass.csv", chunksize=len(dates) * 8) for root in (c, e)
    ]
    for left, right in zip(*pairs, strict=True):
        assert left[ids].equals(right[ids])
        for hill, g in left.groupby("hill"):
            assert hill not in seen and g.element.nunique() == 1
            seen.add(hill)
            assert np.array_equal(g.year, dates.year) and np.array_equal(
                g.day, dates.dayofyear
            )
            count = int(
                (c / f"runs/p{hill}.slp").read_text().splitlines()[1].split()[0]
            )
            for key in cols:
                a, b = g[key].to_numpy(), right.loc[g.index, key].to_numpy()
                assert np.isfinite([a, b]).all()
                i = np.argmax(abs(a - b))
                results.append(
                    [
                        site,
                        hill,
                        count,
                        g.element.iloc[0],
                        key,
                        len(a),
                        a.sum(),
                        b.sum(),
                        (a != b).sum(),
                        dates[i].date(),
                        a[i],
                        b[i],
                    ]
                )
    assert seen == set(range(1, n + 1))
    print(site, len(seen))
pd.DataFrame(
    results,
    columns=[
        "site",
        "hill",
        "ofes",
        "element",
        "metric",
        "days",
        "current",
        "even",
        "changed_days",
        "max_diff_date",
        "current_day",
        "even_day",
    ],
).to_csv(out / "passes.csv", index=False, float_format="%.12g")
