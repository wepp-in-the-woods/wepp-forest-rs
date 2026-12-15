"""Use each accepted segment's downstream endpoint shear, weighted by positive class exchange."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

from cases import ALPHAS, SITES, label
from data import daily, groups, network

work = Path(sys.argv[1])
report = work / "report"
report.mkdir(exist_ok=True)
rows = []
for site in SITES:
    d = daily(work, site, label(0))
    rank, size = network(work, site)
    pd.DataFrame(
        {
            "element": np.arange(len(rank)) + SITES[site][1] + 1,
            "order": rank,
            "area_m2": size,
        }
    ).to_csv(report / (site + "_network.csv"), index=False, float_format="%.12g")
    a = np.memmap(work / (site + "_stress.bin"), dtype="<f8", mode="r").reshape(-1, 4)
    day, ix = a[:, 0].astype(int), a[:, 1].astype(int)
    assert np.isfinite(a).all() and (a[:, 3] > 0).all()
    np.testing.assert_allclose(
        np.bincount(day, weights=a[:, 3], minlength=len(d)),
        d.det,
        rtol=1e-11,
        atol=1e-10,
    )
    for period in ["fit", "test"]:
        for name, mask in groups(d, period).items():
            selected = np.flatnonzero(mask.to_numpy()[day])
            sub = a[selected]
            for order in [0, *np.unique(rank)]:
                sample = sub if not order else sub[rank[ix[selected]] == order]
                if not len(sample):
                    continue
                i = np.argsort(sample[:, 2])
                x, m = sample[i, 2], sample[i, 3]
                c = m.cumsum()
                row = {
                    "site": site,
                    "period": period,
                    "group": name,
                    "order": order,
                    "days": mask.sum(),
                    "det_kg": m.sum(),
                    "below_kg": m[x <= 1].sum(),
                }
                for pct in (10, 25, 50, 75, 90):
                    row[f"p{pct}"] = x[np.searchsorted(c, c[-1] * pct / 100)]
                for alpha in ALPHAS[1:]:
                    y = np.maximum(0, x - 1)
                    row[f"retained_{alpha}"] = (m * (y / (y + alpha))).sum() / c[-1]
                rows.append(row)
                if not order:
                    print(
                        site,
                        period,
                        name,
                        round(c[-1] / 1000, 2),
                        *[round(row[f"p{pct}"], 2) for pct in (10, 50, 90)],
                        round(row["retained_1"], 3),
                        flush=True,
                    )
pd.DataFrame(rows).to_csv(report / "stress.csv", index=False, float_format="%.12g")
