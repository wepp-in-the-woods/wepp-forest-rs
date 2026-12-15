"""Read fixed gauge windows, derive network order and check each daily budget."""

import numpy as np
import pandas as pd

from cases import HERE, SITES


def network(work, site):
    _, nh, nc, _ = SITES[site]
    runs = work / site / "runs"
    top = np.loadtxt(runs / "pw0.str", skiprows=1, dtype=int)
    assert top.shape == (nc, 10)
    slope = (runs / "pw0.slp").read_text().splitlines()
    order, area = {}, {}
    for i, row in enumerate(top):
        element = nh + i + 1
        parents = [j for j in row[4:7] if j]
        ranks = [order[j] for j in parents]
        order[element] = (
            1 if not ranks else max(ranks) + int(ranks.count(max(ranks)) > 1)
        )
        local = float(slope[2 + 3 * i].split()[1]) * float(slope[3 + 3 * i].split()[1])
        for h in row[1:4]:
            if h:
                lines = (runs / f"p{h}.slp").read_text().splitlines()
                local += float(lines[2].split()[1]) * float(lines[3].split()[1])
        area[element] = local + sum(area[p] for p in parents)
    rank = np.array(list(order.values()))
    size = np.array(list(area.values()))
    if site == "black":
        meta = pd.read_csv(
            HERE.parent / "20261215_blackwood_calibration/armoring_coefficients.csv"
        )
        np.testing.assert_array_equal(rank, meta.strahler_order)
        size = meta.fixed_areaup_m2.values
    return rank, size


def gauge(site):
    path = HERE.parent / "20261214_sediment_calibration" / (SITES[site][0] + ".csv")
    d = pd.read_csv(path, index_col="date", parse_dates=["date"])[
        ["period", "event", "obs_sed", "obs_q"]
    ]
    assert d.index.equals(pd.date_range("1980-01-01", d.index.max()))
    d.event = d.event.fillna(0).astype(int)
    return d


def daily(work, site, case):
    f = work / (site + "_" + case)
    d = gauge(site)
    r = pd.read_csv(f / "water_events.csv", float_precision="round_trip")
    assert r.element.eq(sum(SITES[site][1:3])).all()
    np.testing.assert_array_equal(r.year, d.index.year)
    np.testing.assert_array_equal(r.day, d.index.dayofyear)
    metrics = np.fromfile(str(f) + ".bin", dtype="<f8").reshape(len(d), 14)
    assert (
        np.isfinite(metrics).all()
        and (metrics[:, :6] >= 0).all()
        and (metrics[:, 7:] >= 0).all()
    )
    d[
        [
            "surface",
            "local",
            "hill",
            "det",
            "dep",
            "class_error",
            "handoff",
            "sim",
            "volume",
            "c1",
            "c2",
            "c3",
            "c4",
            "c5",
        ]
    ] = metrics
    np.testing.assert_array_equal(r.outlet_sediment_kg, d.sim)
    np.testing.assert_allclose(d.sim, metrics[:, 9:].sum(axis=1), rtol=2e-15, atol=0)
    d["residual"] = d.hill + d.det - d.dep + d.handoff - d.sim
    d["peak"] = r.peak_m3_s.values
    return d


def windows(x, cut):
    pad = x.ge(cut).rolling(3, center=True, min_periods=1).max().astype(bool)
    return (pad & ~pad.shift(fill_value=False)).cumsum().where(pad, 0)


def unmatched(d):
    s = d[d.period.notna()]
    cut = s.obs_sed.quantile(0.95)
    np.testing.assert_array_equal(windows(s.obs_sed, cut), s.event)
    return [
        x.index
        for i, x in s.groupby(windows(s.sim, cut))
        if i and not x.event.any() and x.period.iloc[0] == "test"
    ]


def groups(d, period):
    mask = d.period.eq(period)
    s = d[mask & (d.event > 0)]
    e = s.groupby("event")[["obs_sed", "sim"]].sum()
    ratio = e.sim / e.obs_sed
    flood = e.obs_sed.nlargest(2).index
    outside = mask & d.event.eq(0)
    result = {
        "outside": outside,
        "slow": outside & d.surface.eq(0) & d.local.eq(0),
        "observed": mask & d.event.gt(0),
        "largest_two": d.event.isin(flood),
        "hits": d.event.isin(e.index[ratio.between(0.5, 1.5)]),
        "low": d.event.isin(e.index[ratio < 0.5]),
        "high": d.event.isin(e.index[ratio > 1.5]),
    }
    if period == "test":
        result["unmatched"] = pd.Series(
            d.index.isin([v for idx in unmatched(d) for v in idx]), index=d.index
        )
    return result
