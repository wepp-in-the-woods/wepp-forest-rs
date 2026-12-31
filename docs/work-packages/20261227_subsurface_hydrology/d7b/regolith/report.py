"""Integrate fixed D6 properties over alternative depths. Write static results and offline explorer."""

import base64
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
INPUT = HERE / "results"
METRICS = ["depth", "wp", "fc", "upper", "plant", "drain", "active"]


def stocks(f, layers, depth):
    a = np.zeros((len(f), 3))
    for i, group in f.groupby("profile"):
        ix = group.index
        g = layers.get_group(i)
        prop = g[["wp", "fc", "por"]].values
        bottom = g.dz.cumsum().values
        assert (bottom[-1] == group.d6_mm).all()
        z = depth[ix, None]
        dz = np.clip(z - (bottom - g.dz.values), 0, g.dz.values)
        dz[:, -1] += np.maximum(z[:, 0] - bottom[-1], 0)
        np.testing.assert_allclose(dz.sum(axis=1), z[:, 0])
        a[ix] = dz @ prop
        # Independent cumulative-stock interpolation at layer interfaces.
        knots = np.r_[0, bottom, 5000]
        for j in range(3):
            curve = np.r_[0, np.cumsum(np.diff(knots) * np.r_[prop[:, j], prop[-1, j]])]
            np.testing.assert_allclose(a[ix, j], np.interp(z[:, 0], knots, curve))
    wp, fc, upper = a.T
    assert (wp >= 0).all() and (fc >= wp).all() and (upper >= fc).all()
    return np.column_stack([depth, wp, fc, upper, fc - wp, upper - fc, upper - wp])


def stats(name, f, layers, rows):
    grid = np.loadtxt(INPUT / (name + ".map"), dtype=int)
    ids = np.repeat(*grid[1:].T)
    assert ids.size == np.prod(grid[0])
    np.testing.assert_array_equal(np.bincount(ids)[1:], f.pixels)
    area = f.area_m2.values

    def avg(x):
        return np.average(x, weights=area, axis=0)

    base = stocks(f, layers, f.d6_mm.values)
    restricted = f.restriction.values != "-"
    data = {
        "shape": grid[0].tolist(),
        "cells": grid[1:].tolist(),
        "ofes": json.loads(f.to_json(orient="records")),
        "base": base.round(6).tolist(),
        "models": {},
    }
    for model in ["CESD", "ESD", "NASD"]:
        raw = f[model + "_mm"].values
        order = np.argsort(raw)
        qs = raw[order][
            np.searchsorted(
                area[order].cumsum(), area.sum() * np.array([0.1, 0.5, 0.9])
            )
        ]
        data["models"][model] = {}
        for policy, z in {
            "limit": np.minimum(raw, 1800),
            "survey": np.minimum(raw, np.where(restricted, f.d6_mm, 1800)),
            "full": raw,
            "cut": np.minimum(raw, f.d6_mm.values),
            "pixel": f[model + "_pixel_limit_mm"].values,
        }.items():
            a = stocks(f, layers, z)
            delta = a - base
            assert np.all(delta * (z - f.d6_mm.values)[:, None] >= -1e-8)
            s = {
                "basin": name,
                "model": model,
                "policy": policy,
                "area_m2": area.sum(),
                "ssurgo_mm": avg(f.ssurgo_mm),
                "raw_mm": avg(raw),
                "p10": qs[0],
                "median": qs[1],
                "p90": qs[2],
                "shallower_pct": 100 * avg(raw < f.ssurgo_mm),
                "deeper_pct": 100 * avg(raw > f.ssurgo_mm),
                "extended_pct": 100 * avg(z > f.d6_mm),
                "restricted_gain_mm": avg(np.maximum(0, delta[:, 5]) * restricted),
                "restricted_pct": 100 * avg(restricted),
                "above1800_pct": 100 * avg(raw > 1800),
                "shallow_ofe_pct": 100 * avg(raw < 500),
            }
            for key in ["under500", "over1800", "at100", "zero"]:
                s[key + "_pixel_pct"] = (
                    100 * f[model + "_" + key].sum() / f.pixels.sum()
                )
            for label, x in [
                ("base", base),
                ("new", a),
                ("delta", delta),
                ("loss", np.minimum(delta, 0)),
                ("gain", np.maximum(delta, 0)),
            ]:
                s.update({k + "_" + label + "_mm": v for k, v in zip(METRICS, avg(x))})
            rows.append(s)
            data["models"][model][policy] = {
                "summary": s,
                "values": a.round(6).tolist(),
            }
    return data


def build(folder):
    layers = pd.read_csv(INPUT / "profiles.csv").groupby("profile")
    rows = []
    data = {
        key: stats(key, f.reset_index(drop=True), layers, rows)
        for key, f in pd.read_csv(INPUT / "terrain.csv").groupby("basin", sort=False)
    }
    pd.DataFrame(rows).to_csv(folder / "summary.csv", index=False, float_format="%.10g")
    payload = json.dumps(
        data, separators=(",", ":"), allow_nan=False, default=float
    ).encode()
    theme = (HERE.parents[4] / "tools/pages/theme.css").read_text()
    css = (
        (HERE.parents[1] / "d7a/viewer.html")
        .read_text()
        .split("__THEME__", 1)[1]
        .split("</style>", 1)[0]
    )
    html = (
        (HERE / "viewer.html")
        .read_text()
        .replace("__CSS__", theme + css)
        .replace("__JS__", (HERE / "plots.js").read_text())
        .replace("__DATA__", base64.b64encode(gzip.compress(payload, mtime=0)).decode())
    )
    (folder / "regolith.html").write_text(html)


if __name__ == "__main__":
    build(Path(sys.argv[1]) if len(sys.argv) > 1 else HERE)
