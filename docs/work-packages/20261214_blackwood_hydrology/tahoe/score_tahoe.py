import sys

import numpy as np
import pandas as pd

t = pd.read_csv(sys.argv[1], parse_dates=["date"], index_col=0)
runs = [x for x in t if x not in ("obs", "estimated", "jul20_sed")]


def skills(x, y):
    r = x.corr(y)
    a = x.std() / y.std()
    b = x.sum() / y.sum()
    return [
        1 - np.linalg.norm([r - 1, a - 1, b - 1]),
        1 - ((x - y) ** 2).sum() / ((y - y.mean()) ** 2).sum(),
        100 * (b - 1),
    ]


rows = []
for label, start, end in [
    ("paper", "1990", "2014-09-30"),
    ("common", "1992", "2014-09-30"),
    ("extension", "1993", "2014-09-30"),
    ("overlap", "1990", "1992-09-29"),
    ("post_spin", "1992", "1992-09-29"),
    ("jul_full", "1990", "2016-12-31"),
]:
    d = t.loc[start:end]
    if not d.index[-1].is_month_end:
        d = d.iloc[: -d.index[-1].day]
    for k in runs:
        g = t.loc[start:end]
        if g[k].isna().any():
            continue
        x = g[k]
        y = g.obs
        m = d.groupby(d.index.to_period("M")).mean()
        # Whole water years from October through September only.
        wy = d.loc[f"{start}-10-01" :]
        z = wy.groupby(wy.index.year + (wy.index.month >= 10).astype(int)).sum()
        if len(wy) and wy.index[-1].strftime("%m-%d") != "09-30":
            z = z.iloc[:-1]
        a = skills(z[k], z.obs)[:2] if len(z) > 1 else [np.nan, np.nan]
        rows.append(
            [
                label,
                k,
                len(x),
                sum(g.estimated),
                sum(x == 0),
                x.mean(),
                y.mean(),
                *skills(x, y),
                *skills(m[k], m.obs)[:2],
                *a,
                *skills(x[~g.estimated], y[~g.estimated])[:2],
            ]
        )
r = pd.DataFrame(
    rows,
    columns=[
        "period",
        "name",
        "days",
        "estimated",
        "zeros",
        "model_mean",
        "obs_mean",
        "kge",
        "nse",
        "bias_pct",
        "month_kge",
        "month_nse",
        "wy_kge",
        "wy_nse",
        "kge_no_estimates",
        "nse_no_estimates",
    ],
)
print(r.loc[r.period.isin(["paper", "overlap"])].round(3).to_string(index=False))
r.to_csv(sys.argv[2], index=False, float_format="%.10g")
