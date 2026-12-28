"""Independent checks on committed D7b data and the embedded report. No model runs."""

import base64
import gzip
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent


def check(basin, embedded):
    def read(name):
        return pd.read_csv(HERE / basin / (name + ".csv"))

    for path in sorted((HERE / basin).glob("*.csv")):
        expected = json.loads(
            pd.read_csv(path).to_json(orient="records", double_precision=12)
        )
        assert expected == embedded[path.stem], path

    black = basin == "blackwood"
    a = read("closure").set_index("model")
    c = "D25" if black else "Map"
    n = 601 if black else 864
    b = 0.04 if black else 0.12
    h = read("hills")
    assert h.hill.tolist() == list(range(1, n + 1))
    assert h.ofes.sum() == (2335 if black else 1904)
    if black:
        assert (h.history == "fresh").sum() == 105
        assert (h.new == 0.1).sum() == 113
        old = (
            pd.read_csv(HERE.parent / "d7a/passes.csv")
            .query("model=='D25'")
            .sort_values("hill")
        )
        np.testing.assert_array_equal(h.control_pass, old.pass_sha256)
    else:
        assert (h.new == 0.1).all() and (h.old < 0.1).sum() == 623
    daily = read("daily").set_index("date")
    daily.index = pd.to_datetime(daily.index)
    assert daily.index.equals(
        pd.date_range("1980-01-01", "2025-12-31" if black else "2003-12-31")
    )
    dates = daily.index
    area = h.area.sum()
    for key, suffix, col in [(c, "", "control_pass"), ("Rule", "_rule", "rule_pass")]:
        np.testing.assert_allclose(area, a.loc[key, "area"], atol=1e-4, rtol=0)
        assert (
            hashlib.sha256("".join(h[col]).encode()).hexdigest() == a.loc[key, "passes"]
        )
        z = daily.loc["1989":"2005"] if black else daily.loc["1982":"2002"]
        for field in ("base", "surface", "lateral", "deep", "et", "liquid", "precip"):
            weighted = np.average(h[field + suffix], weights=h.area)
            np.testing.assert_allclose(
                weighted, z[key + "_" + field].sum() / z.index.year.nunique(), rtol=1e-9
            )
        base = daily[key + "_base"]
        pred = base.shift(fill_value=0) * (1 - b) + b * daily[key + "_deep"]
        np.testing.assert_allclose(base, pred, rtol=4 * np.finfo("f4").eps, atol=1e-10)
        water = (
            daily[key + "_precip"]
            - daily[key + "_liquid"]
            - daily[key + "_swe"].diff().fillna(daily[key + "_swe"])
        )
        np.testing.assert_allclose(
            water.abs().max(), a.loc[key, "max_snow_mm"], atol=2e-8
        )
    errors = []
    for row in read("fit").itertuples():
        first, last = row.period.split("–")
        q = daily.loc[first:last].dropna(subset=["obs"])
        if row.mask == "measured":
            q = q[q.estimated == 0]
        if row.step == "monthly":
            q = q.groupby([q.index.year, q.index.month]).mean()
        assert row.n == len(q)
        v = q[row.model]
        o = q.obs
        nse = 1 - ((v - o) ** 2).sum() / ((o - o.mean()) ** 2).sum()
        kge = 1 - np.sqrt(
            (v.corr(o) - 1) ** 2
            + (v.std() / o.std() - 1) ** 2
            + (v.sum() / o.sum() - 1) ** 2
        )
        errors += [
            abs(row.nse - nse),
            abs(row.kge - kge),
            abs(row.joint - (nse + kge) / 2),
        ]
    assert max(errors) < 1e-9
    for row in read("budget").itertuples():
        first, last = row.period.split("–")
        q = daily.loc[first : ("2002" if last == "2003" else last)]
        if row.season != "Annual":
            start = {"Nov–Mar": 11, "Apr–Jul": 4, "Aug–Oct": 8}[row.season]
            q = q[
                (q.index.month - start) % 12
                < (5 if start == 11 else 4 if start == 4 else 3)
            ]
        np.testing.assert_allclose(
            row.outlet, q[row.model].sum() * 86400000 / area / row.years, rtol=2e-10
        )
        if row.model != "obs":
            np.testing.assert_allclose(
                row.delivery, row.base + row.surface + row.lateral
            )
            np.testing.assert_allclose(row.base_pct, 100 * row.base / row.delivery)
    for r in read("events").itertuples():
        i = dates.get_loc(r.date)
        v = daily[r.model].iloc[i - 3 : i + 4].to_numpy()
        np.testing.assert_allclose(
            [r.best, r.best, r.sim7, r.sim3],
            [max(v[2:5]), v[3 + r.lag], v.sum() * 86400, v[4:].sum() * 86400],
        )
    screens = read("screens")
    change = np.where(
        screens.observed.isna(),
        abs(screens.rule_value - screens.control_value),
        abs(screens.rule_value - screens.observed)
        - abs(screens.control_value - screens.observed),
    )
    np.testing.assert_allclose(screens.change, change, atol=1e-8)
    assert (screens.flag == (change > screens.limit)).all()
    if black:
        half = read("half")
        for day, x in half.groupby(half.start.str[:10]):
            assert len(x) == 48
            for key in ["D25", "Survey", "Rule"]:
                np.testing.assert_allclose(
                    x[key].mean(), daily.at[pd.Timestamp(day), key], rtol=2e-7
                )
        grid = read("flights")
        prev = pd.read_csv(HERE.parent / "d7a/grids.csv").query(
            "source=='ASO' and group=='all' and model=='D25'"
        )
        assert grid.close.tolist() == prev.close.tolist()
        np.testing.assert_allclose(grid.swe_control, prev.swe_mm)
        np.testing.assert_allclose(grid.swe_obs, prev.grid_mm)
        assert (grid.panel_cells < grid.cells).all()
        station = read("stations")
        assert len(station) == 2 * len(station.drop_duplicates(["site", "hill"]))
        peak = station.pivot(index=["site", "hill"], columns="model", values="peak_mae")
        melt = station.pivot(index=["site", "hill"], columns="model", values="melt_mae")
        assert (peak.Rule == peak.D25).all() and (melt.Rule == melt.D25).all()
        sampled = grid[grid.close == grid.end]
        assert (abs(sampled.swe_rule - sampled.swe_control) < 0.005).all()
        np.testing.assert_array_equal(sampled.depth_rule, sampled.depth_control)
        d = read("dry").query("period=='1980–2025' and model=='obs'").iloc[0]
        check = (
            pd.read_csv(HERE.parent / "d7a1/observed.csv")
            .query("period=='1980–2025'")
            .iloc[0]
        )
        assert d.windows == check.dry_n
        np.testing.assert_allclose(d.retained_pct, 100 * check.retained_7d)
    print(basin, len(errors), "score checks, max error", max(errors))


if __name__ == "__main__":
    text = (HERE / "boundary.html").read_text()
    raw = re.search(
        r'<script id="payload" type="application/octet-stream">([^<]+)</script>', text
    )[1]
    obj = json.loads(gzip.decompress(base64.b64decode(raw)))
    for basin in ("blackwood", "cedar"):
        check(basin, obj[basin])
