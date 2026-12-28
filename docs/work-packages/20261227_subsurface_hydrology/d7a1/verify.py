"""Cross-check D7a1 committed reductions without loading the model archives."""

from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def read(name):
    return pd.read_csv(HERE / f"{name}.csv")


def verify():
    x = read("daily")
    dates = pd.to_datetime(x.date)
    assert dates.tolist() == list(pd.date_range("1980-01-01", "2025-12-31"))
    paired = pd.read_csv(HERE.parent / "d7a/daily.csv")
    np.testing.assert_array_equal(
        paired[["date", "estimated"]], x[["date", "estimated"]]
    )
    np.testing.assert_allclose(paired[["obs", "F", "D25"]], x[["obs", "F", "D25"]])
    err = []
    for row in read("results").itertuples():
        first, last = map(int, row.period.split("–"))
        mask = dates.dt.year.between(first, last)
        q = x.loc[mask, row.model]
        obs = x.obs[mask]
        r = q.corr(obs)
        kge = 1 - np.sqrt(
            (1 - r) ** 2
            + (1 - q.std() / obs.std()) ** 2
            + (1 - q.mean() / obs.mean()) ** 2
        )
        nse = 1 - ((obs - q) ** 2).sum() / ((obs - obs.mean()) ** 2).sum()
        base = x.loc[mask, row.model + "_base"].sum() / (last - first + 1)
        np.testing.assert_allclose(base, row.base)
        np.testing.assert_allclose(row.base_pct, 100 * base / row.delivery)
        np.testing.assert_allclose(row.surface + row.lateral + row.base, row.delivery)
        err.extend(
            [abs(kge - row.kge), abs(nse - row.nse), abs((kge + nse) / 2 - row.joint)]
        )
    assert max(err) < 1e-8
    print(len(err), "scores, max error", max(err))
    # Equivalent recurrence for release, independent of the explicit stock update.
    for key in [
        k
        for k in x.columns
        if k == "Survey_base" or (k.startswith("B") and k.endswith("_base"))
    ]:
        b = 0.04 if key == "Survey_base" else int(key[1:4]) / 1000
        recharge = x.Survey_deep if key == "Survey_base" else x.deep
        predicted = (1 - b) * x[key].shift(fill_value=0) + b * recharge
        np.testing.assert_allclose(
            x[key], predicted, atol=5e-8, rtol=4 * np.finfo("f4").eps
        )
    y = read("half")
    for row in read("storms").itertuples():
        z = y[y.event == row.event]
        assert len(z) == 96
        np.testing.assert_allclose(z[row.model].max(), row.peak)
        # The observer reports integrated half-hour means.
        for date, a in z.groupby(z.start.str[:10]):
            daily = x.loc[x.date == date, row.model].item()
            np.testing.assert_allclose(
                a[row.model].mean(), daily, rtol=2 * np.finfo("f4").eps
            )
    soil = read("by_soil").groupby("case").deep_basin_mm.sum()
    result = read("results").query("period=='1989–2005'").set_index("model")
    np.testing.assert_allclose(
        soil, result.loc[soil.index, "deep"], rtol=4 * np.finfo("f4").eps
    )
    # Compare the 0.04/day screen to each independently generated PASS history.
    reference = read("sweep").query("b == 0.04").set_index("source")
    for model, source in [("D25", "D25"), ("B040", "uniform"), ("Survey", "Survey")]:
        np.testing.assert_allclose(
            reference.loc[source, ["base_1989_2005", "base_pct_1989_2005"]].to_numpy(
                float
            ),
            result.loc[model, ["base", "base_pct"]].to_numpy(float),
            rtol=4 * np.finfo("f4").eps,
        )
    panel = read("panel")
    for n in (12, 36):
        k = panel[(panel["first"] == 1989) & (panel.hills == n)].copy()
        k["K"] = pd.to_numeric(k.k_mm_h, errors="coerce")
        k = k.dropna(subset=["K"]).sort_values("K")
        assert (
            len(k) == 8
            and k.base.is_monotonic_increasing
            and k.base_pct.is_monotonic_increasing
        )
        for target, column in [(1062 * 0.399, "base"), (39.9, "base_pct")]:
            assert k[column].min() < target < k[column].max()
            print(n, column, "interpolated K, mm/h", np.interp(target, k[column], k.K))
    assert (
        len(read("checks")) == len(read("survey_checks")) == 601
        and len(read("verification")) == 36
    )
    print("Release, observed half-hour windows and recharge checks passed.")


if __name__ == "__main__":
    verify()
