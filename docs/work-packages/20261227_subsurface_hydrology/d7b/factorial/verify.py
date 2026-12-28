"""Check the published tables without model archives or a network connection."""

import base64
import gzip
import json
import re
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
DATA = HERE / "results"


def read(name):
    return pd.read_csv(DATA / f"{name}.csv")


def main():
    html = (HERE / "cedar.html").read_text()
    decoded = json.loads(
        gzip.decompress(base64.b64decode(re.search('id="payload">([^<]+)', html)[1]))
    )
    assert sorted(decoded) == sorted(p.stem for p in DATA.glob("*.csv"))
    for name, rows in decoded.items():
        assert (
            json.loads(read(name).to_json(orient="records", double_precision=12))
            == rows
        ), name
    records = read("summary")
    assert set(zip(records.map_multiplier, records.anisotropy, records.bfcoeff)) == set(
        product([0.25, 0.125], [10, 25], [0.12, 0.04])
    )
    q = read("daily").set_index("date")
    prior = pd.read_csv(HERE.parent / "cedar/daily.csv").set_index("date")
    assert q.index.equals(prior.index) and q.index.is_unique and len(q) == 8766
    np.testing.assert_allclose(
        q[["obs", "estimated", "map"]], prior[["obs", "estimated", "Map"]], rtol=1e-10
    )
    sample = q.loc["1982":"2003-09-29"]
    assert len(sample) == 7942 and sample.estimated.sum() == 304
    o = sample.obs
    storms = read("events")
    frozen = pd.read_csv(HERE.parent / "cedar/events.csv").query("model=='Map'")
    closure = read("closure").set_index("model")
    assert (
        closure.inputs.nunique() == 8
        and closure.passes.nunique() == 4
        and closure.outlet.nunique() == 8
    )
    tests = read("verification")
    assert len(tests) == 24 and (tests.days == 8766).all()
    for row in records.itertuples():
        key = row.model
        y = sample[key]
        kge = 1 - np.sqrt(
            (y.corr(o) - 1) ** 2
            + (y.std() / o.std() - 1) ** 2
            + (y.sum() / o.sum() - 1) ** 2
        )
        nse = 1 - ((y - o) ** 2).sum() / ((o - o.mean()) ** 2).sum()
        np.testing.assert_allclose(
            [row.nse, row.kge, row.joint, row.bias_pct],
            [nse, kge, (nse + kge) / 2, 100 * (y.sum() / o.sum() - 1)],
            atol=1e-8,
        )
        soil = key.removesuffix("04")
        assert closure.at[key, "passes"] == closure.at[soil, "passes"]
        np.testing.assert_allclose(row.delivery, row.base + row.surface + row.lateral)
        np.testing.assert_allclose(row.base_pct, 100 * row.base / row.delivery)
        for k in ["base", "lateral", "surface", "et", "deep", "precip"]:
            field = (key if k == "base" else soil) + "_" + k
            np.testing.assert_allclose(
                getattr(row, k), q.loc["1982-01-01":"2002-12-31", field].sum() / 21
            )
        # Independently convolve daily inputs with geometric survival, rather
        # than advancing the storage recurrence used to prepare the routes.
        b = row.bfcoeff
        predicted = np.convolve(q[soil + "_deep"], b * (1 - b) ** np.arange(len(q)))[
            : len(q)
        ]
        np.testing.assert_allclose(
            q[key + "_base"], predicted, rtol=4 * np.finfo("f4").eps, atol=1e-9
        )
        subset = storms[storms.model == key]
        assert subset.date.tolist() == frozen.date.tolist()
        for event in subset.itertuples():
            i = q.index.get_loc(event.date)
            z = q.iloc[i - 3 : i + 4]
            np.testing.assert_allclose(
                [event.best, event.same, event.sim7, event.obs7, event.sim3],
                [
                    z[key].iloc[2:5].max(),
                    z[key].iloc[3],
                    86400 * z[key].sum(),
                    86400 * z.obs.sum(),
                    86400 * z[key].iloc[4:].sum(),
                ],
            )
    effects = read("effects")
    assert effects.groupby("factor").size().tolist() == [4, 4, 4]
    for contrast in effects.itertuples():
        a, b = [
            records.set_index("model").loc[key]
            for key in (contrast.start, contrast.end)
        ]
        changed = [
            k for k in ["map_multiplier", "anisotropy", "bfcoeff"] if a[k] != b[k]
        ]
        assert changed == [contrast.factor]
        np.testing.assert_allclose(contrast.joint, b.joint - a.joint, atol=2e-12)
    print(
        "Verified embedded tables, full-period scores, component budgets, reservoirs, 800 event windows and 12 matched effects."
    )


if __name__ == "__main__":
    main()
