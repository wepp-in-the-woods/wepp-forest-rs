"""Hourly water accounting for H417 and H572. OFE depths are local."""

import hashlib
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from study import EVENT, HERE, NAMES, write

fields = [
    "year",
    "day",
    "ofe",
    "hour",
    "layer",
    "area",
    "slope",
    "length",
    "input",
    "dz",
    "opening",
    "ice",
    "wp",
    "fc",
    "ul",
    "threshold",
    "ks",
    "lateral_k",
    "hk",
    "coca",
    "cpm",
    "rock",
    "down",
    "up",
    "lat",
    "returned",
    "closing",
    "postperc",
    "prelat",
]


def site(work, k, mode, h):
    log = work / "event" / f"{mode}-{h}.log"
    folder = log.with_suffix("")
    manifest = pd.read_csv(HERE.parent / "calibrated" / f"{mode}-passes.csv").set_index(
        "hill"
    )
    with (folder / f"H{h}.hbp").open("rb") as f:
        assert (
            hashlib.file_digest(f, "sha256").hexdigest() == manifest.at[h, "hbp_sha256"]
        )
    return read_hours(log, k, h)


def read_hours(log, k, h):
    folder = log.with_suffix("")
    with log.open() as f:
        z = pd.DataFrame(
            [json.loads(s[3:]) for s in f if s.startswith("BW,")], columns=fields
        )
    z[fields[:5]] = z[fields[:5]].astype(int)
    assert z.year.eq(2002).all() and z.ice.eq(0).all()
    z["date"] = pd.Timestamp("2002-01-01") + pd.to_timedelta(z.day - 1, unit="D")
    g = z.groupby(["date", "ofe", "hour"])
    assert z.layer.eq(g.cumcount() + 1).all()
    assert g.ngroups == len(EVENT) * 24 * (2 if h == 417 else 1)
    # Layer inputs, including any vertical return, minus every recorded sink.
    top = z.layer.le(2)
    z["span"] = z.dz.where(top, 0)
    z["net"] = z.down - g.up.shift(-1, fill_value=0)
    residual = (
        z.opening
        + z.input * z.span / g.span.transform("sum")
        + g.net.shift(1, fill_value=0)
        - z.net
        - (z.postperc - z.prelat)
        - z.lat
        - z.returned.where(z.layer == 1, 0)
        - z.closing
    )
    eps = np.finfo(np.float32 if k == "S" else float).eps
    assert (residual.abs() <= 16 * eps * (z.dz + z.input.abs())).all(), z.loc[
        residual.abs().idxmax()
    ]
    z["max_residual"] = residual.abs()
    last = z.layer.eq(g.layer.transform("max"))
    z["base"] = z.lat.where(last, 0)
    z["above"] = z.lat.where(~last, 0)
    z["pre"] = z.prelat.where(z.up == 0, z.ul) + g.up.shift(-1, fill_value=0).where(
        z.up == 0, 0
    )
    # Isolate an hour with only bottom-layer support to verify the magnitude.
    z["sole"] = last & (z.pre < z.ul) & (z.pre > z.threshold)
    a = (
        g[["input", "returned"]]
        .first()
        .join(g[["above", "base"]].sum())
        .join(g.max_residual.max())
    )
    a = a.join(
        g[
            [
                "opening",
                "closing",
                "pre",
                "threshold",
                "ul",
                "lateral_k",
                "dz",
                "length",
                "slope",
                "sole",
            ]
        ].last()
    ).reset_index()
    # A subsaturated bottom is necessary, but a shallower perched zone can also conduct.
    z["eligible"] = (g.pre.shift(-1, fill_value=0) >= g.ul.shift(-1, fill_value=0)) & (
        z.pre >= z.threshold
    )
    assert z.loc[z.lat.gt(0), "eligible"].all()
    a["sole"] &= g.eligible.sum().values == 1
    a["fraction"] = (
        3600
        * a.lateral_k
        * a.dz
        * a.slope
        / np.hypot(1, a.slope)
        / a.length
        / (a.ul - a.threshold)
    )
    b = a[a.sole]
    np.testing.assert_allclose(
        b.base,
        np.minimum(1, b.fraction) * (b.pre - b.threshold),
        rtol=32 * np.finfo(np.float32).eps,
        atol=eps,
    )
    wat = pd.read_parquet(folder / "interchange/H.wat.parquet")
    wat = wat[wat.year.eq(2002) & wat.julian.isin(EVENT.day_of_year)]
    daily = a.groupby(["date", "ofe"])[["base", "above"]].sum().sum(axis=1)
    np.testing.assert_array_equal(
        wat.julian, daily.index.get_level_values(0).day_of_year
    )
    np.testing.assert_array_equal(wat.OFE, daily.index.get_level_values(1))
    np.testing.assert_allclose(
        wat.latqcc, daily * 1000, rtol=32 * np.finfo(np.float32).eps
    )
    if h == 417:
        np.testing.assert_allclose(
            wat.SubRIn.values[1::2],
            wat.latqcc.values[::2],
            rtol=32 * np.finfo(np.float32).eps,
        )
    for col in [
        "input",
        "returned",
        "base",
        "above",
        "max_residual",
        "opening",
        "closing",
        "pre",
        "threshold",
        "ul",
    ]:
        a[col] *= 1000
    a["lateral_k"] *= 3.6e6
    return a.assign(model=k, hill=h)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    traces = [site(root, k, m, h) for k, m in NAMES.items() for h in [417, 572]]
    write(pd.concat(traces), Path(sys.argv[2]), "hours")
