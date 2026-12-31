"""Paired calendar-year sensitivity of seasonal and flood metrics."""

import numpy as np
import pandas as pd


def sensitivity(daily, floods, pairs):
    q = daily[daily.use]
    summer = q[q.index.month.isin([7, 8, 9])]
    years = q.index.year.unique()
    # Same year draws across models, following the D7b convention.
    n = len(years)
    weights = np.random.default_rng(20261226).multinomial(
        n, np.full(n, 1 / n), size=10000
    )
    autumn = floods[floods.autumn].set_index("date")
    rows = []

    def ratio(metric, a, b, top, bottom, scale):
        by_year = lambda s: (
            s.groupby(s.index.year).sum().reindex(years, fill_value=0).to_numpy()
        )
        y, z = by_year(top), by_year(bottom)
        den = weights @ z
        assert np.all(den > 0)
        spread = scale * (weights @ y) / den
        lo, hi = np.quantile(spread, [0.025, 0.975])
        rows.append(
            {
                "base": a,
                "trial": b,
                "metric": metric,
                "effect": scale * y.sum() / z.sum(),
                "lo": lo,
                "hi": hi,
            }
        )

    for a, b in pairs:
        for sub, metric in [(q, "daily"), (summer, "summer")]:
            ratio(
                metric + "_bias_pp", a, b, sub[b + "_q"] - sub[a + "_q"], sub.obs, 100
            )
        u, v = [autumn[autumn.model == k] for k in (a, b)]
        ratio("autumn_bias_pp", a, b, v.sim7_mm - u.sim7_mm, u.obs7_mm, 100)
        ratio("autumn_mae_m3_s", a, b, v.mae - u.mae, u.obs * 0 + 1, 1)
        ratio(
            "autumn_volume_abs_mm",
            a,
            b,
            (v.sim7_mm - v.obs7_mm).abs() - (u.sim7_mm - u.obs7_mm).abs(),
            u.obs * 0 + 1,
            1,
        )
    return pd.DataFrame(rows)
