"""Summarize full station histories and independently check hourly stocks."""

import re
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from run_study import ARMS, HERE, KEYS, SITES

# isort: split
from measure import DATES, EVAL, WY, YEARS, annual, observations, scores, snow_fields

sys.path.insert(0, str(HERE.parent / "retention"))
from replay import CODES, windows

EVENTS = [
    ("1996-12-29", "1997-01-01"),
    ("2005-12-30", "2006-01-01"),
    ("2017-01-08", "2017-01-09"),
    ("2018-04-06", "2018-04-08"),
    ("2022-04-23", "2022-05-02"),
]


def audit(folder, sim, key):
    z = np.memmap(folder / "hours.bin", dtype="<f8", mode="r").reshape(-1, 24, 16)
    dates = CODES.get_indexer(z[:, 0, 0])
    assert min(dates) >= 0 and np.all(np.diff(dates) > 0)
    assert (z[:, :, 0] == z[:, 0:1, 0]).all() and (z[:, :, 1] == np.arange(1, 25)).all()
    assert np.isfinite(z).all() and z.min() >= 0
    _, _, p, r, i0, l0, d0, m, i, l, d, c, extra, out, rout, tail = z.reshape(-1, 16).T
    assert (
        (i0[1:] == i[:-1]).all()
        and (l0[1:] == l[:-1]).all()
        and (d0[1:] == d[:-1]).all()
    )
    assert (r <= p).all() and (m <= i0).all() and (l <= c).all() and (rout <= r).all()
    assert ((i > 0) == (d > 0)).all() and not l[i == 0].any()
    eps = np.finfo("f8" if key["mode"] == "D" else "f4").eps
    scale = i0 + l0 + p
    err = i0 + l0 + p - i - l - out
    ice_err = i0 + p - r - m - i
    liq_err = l0 + m + r - out - l
    capacity = np.minimum(
        (d - i / 0.917) * (0.01 if key["arm"] == "pore" else 0), 0.522 * d - i
    )
    assert (i + l <= 0.522 * d * (1 + 16 * eps)).all()
    for v in [err, ice_err, liq_err]:
        assert (abs(v) <= 16 * eps * scale).all(), (key, abs(v).max())
    assert (abs(c - capacity) <= 16 * eps * d).all()
    assert (abs(l - np.minimum(l0 + m + r, capacity)) <= 16 * eps * (scale + d)).all()
    sel = DATES[dates]

    def total(v):
        return v.reshape(-1, 24).sum(axis=1) * 1000

    def close(v):
        return v[23::24] * 1000

    for name, target in [("s", close(i + l)), ("r", total(out)), ("p", total(p))]:
        diff = abs(sim.loc[sel, name].values - target)
        assert (diff <= np.finfo("f4").eps * target + 32 * eps * target).all(), (
            key,
            name,
            diff.max(),
        )
    assert not sim.s.drop(sel).any()
    sim["liq"] = sim["melt_mm"] = sim["snow"] = 0.0
    sim.loc[sel, ["liq", "melt_mm", "snow"]] = np.c_[close(l), total(m), total(p - r)]
    return dict(
        **key,
        hours=len(i),
        midnights=len(dates),
        pending_days=tail[23::24].sum(),
        max_liquid_mm=l.max() * 1000,
        max_density=np.divide(
            1000 * (l + i), d, out=np.zeros_like(i), where=d > 0
        ).max(),
        cap_extra_mm=1000 * extra.sum(),
        exhausted=((i0 > 0) & (i == 0)).sum(),
        exhausted_with_rain=((i0 > 0) & (i == 0) & (r > 0)).sum(),
        rain_on_ice_no_melt=((r > 0) & (i0 > 0) & (m == 0)).sum(),
        shrinking_no_input=((r == 0) & (m == 0) & (out > 0)).sum(),
        max_hour_mm=abs(err).max() * 1000,
        max_ice_mm=abs(ice_err).max() * 1000,
        max_liquid_error_mm=abs(liq_err).max() * 1000,
    )


def load(path, source, key, rows):
    t = pd.read_parquet(path / "out/interchange/H.wat.parquet")
    assert len(t) == len(DATES) and (t.OFE == 1).all()
    assert (t.year == DATES.year).all() and (t.julian == DATES.day_of_year).all()
    depth, rho = snow_fields((path / "out/H195.hbp").read_bytes(), 1).T
    t.index = DATES
    a = pd.DataFrame({"s": t["Snow-Water"], "p": t.P, "r": t.RM, "d": depth})
    diff = abs(a.s - depth * rho)
    u = np.finfo("f4").eps.item() / 2
    assert (diff <= (1 / (1 - u) ** 4 - 1) * a.s + 0.5e-9 * rho).all(), key
    assert a.ge(0).all().all()
    residual = a.p - a.r - np.diff(a.s, prepend=0.0)
    log = (path / "run0.log").read_text()
    checks = re.findall(r"max_signed_m3=(\S+) bound_m3=(\S+)", log)
    assert len(checks) == (5 if key["mode"] == "D" else 0)
    assert all(abs(float(x)) <= float(y) for x, y in checks)
    rows["balance"].append(
        dict(
            **key,
            checks=len(checks),
            source_mm=source,
            received_mm=a.p.sum(),
            released_mm=a.r.sum(),
            terminal_mm=a.s.iloc[-1],
            balance_mm=residual.sum(),
            max_day_mm=residual.abs().max(),
            date=residual.abs().idxmax().date(),
            max_hbp_mm=diff.max(),
        )
    )
    if key["arm"] != "legacy":
        rows["audit"].append(audit(path.with_name(path.name + "-audit"), a, key))
    return a


def summarize(key, a, obs, win, rows):
    o = obs.loc[EVAL]
    x = a.loc[EVAL]
    y = []
    for yr in YEARS:
        sel = WY == yr
        aa = annual(x.s.values[sel])
        bb = annual(o.s.values[sel])

        def lag(k, aa=aa, bb=bb):
            return np.nan if None in [aa[k], bb[k]] else aa[k] - bb[k]

        y.append(
            dict(
                **key,
                year=yr,
                n=sel.sum(),
                peak_mm=aa["peak"],
                obs_peak_mm=bb["peak"],
                peak_lag=lag("when"),
                half_lag=lag("half"),
                out_lag=lag("out"),
                abs_sum_mm=abs(x.s.values[sel] - o.s.values[sel]).sum(),
            )
        )
    rows["annual"].extend(y)
    y = pd.DataFrame(y)
    v = o.WTEQ.str.startswith("V/")
    common = (o.s > 0) & (o.d > 0) & (x.s > 0) & (x.d > 0)
    rows["metrics"].append(
        dict(
            **key,
            **scores(x.s, o.s),
            v_mae=abs(x.s[v] - o.s[v]).mean(),
            depth_n=o.d.count(),
            density_n=common.sum(),
            median_density=(x.s[common] / x.d[common]).median(),
            obs_median_density=(o.s[common] / o.d[common]).median(),
            depth_mae_m=abs(x.d - o.d).mean(),
            depth_bias_m=(x.d - o.d).mean(),
            peak_bias=(y.peak_mm - y.obs_peak_mm).mean(),
            peak_mae=abs(y.peak_mm - y.obs_peak_mm).mean(),
            peak_lag=y.peak_lag.mean(),
            half_lag=y.half_lag.mean(),
            out_n=y.out_lag.count(),
            out_lag=y.out_lag.mean(),
            out_mae=abs(y.out_lag).mean(),
        )
    )
    for tag, idx in [
        ("dry", win[win.kind < 4].index),
        ("wet", win[win.kind == 4].index.intersection(EVAL)),
        ("all", EVAL),
    ]:
        for month in [3, 4, 5, 0]:
            dates = idx[idx.month == month] if month else idx
            if tag == "all" and not month:
                continue
            b = a.loc[dates]
            delta = a.s.diff()[dates]
            ref = obs.s.diff()[dates]
            rows["windows"].append(
                dict(
                    **key,
                    sample=tag,
                    month=month,
                    n=len(b),
                    bare=(a.s.shift()[dates] == 0).sum(),
                    mae=abs(b.s - obs.s[dates]).mean(),
                    bias=(b.s - obs.s[dates]).mean(),
                    obs_change=ref.mean(),
                    change=delta.mean(),
                    change_mae=abs(delta - ref).mean(),
                    p=b.p.mean(),
                    rm=b.r.mean(),
                )
            )
    for start, end in EVENTS:
        b = a.loc[start:end]
        o = obs.loc[start:end]
        prior = pd.Timestamp(start) - pd.Timedelta(days=1)
        rows["events"].append(
            dict(
                **key,
                start=start,
                end=end,
                obs_open=obs.s[prior],
                obs_close=o.s.iloc[-1],
                obs_p=o.obs_p.sum(min_count=len(o)),
                opening=a.s[prior],
                closing=b.s.iloc[-1],
                p=b.p.sum(),
                rm=b.r.sum(),
                snow=b.snow.sum() if "snow" in b else None,
                melt_mm=b.melt_mm.sum() if "snow" in b else None,
                liquid_open=a.liq[prior] if "liq" in b else None,
                liquid_close=b.liq.iloc[-1] if "liq" in b else None,
            )
        )


def station(args):
    work, root, site = args
    rows = {
        k: []
        for k in ["metrics", "annual", "audit", "balance", "pairs", "windows", "events"]
    }
    obs = (
        observations(site)
        .reindex(DATES)
        .rename(columns={"obs_swe": "s", "obs_depth": "d"})
    )
    assert obs.s.loc[EVAL].ge(0).all()
    win = windows(root, site)
    source = pd.read_parquet(root / str(site) / "daily.cli.parquet").precip_mm.sum()
    series = {"obs": obs.loc[EVAL, ["s", "d", "obs_p"]]}
    for case in KEYS:
        sim = {}
        for mode in "DS":
            for arm in ARMS:
                key = {"site": site, "mode": mode, "case": case, "arm": arm}
                a = load(
                    work / str(site) / (mode + "-" + case) / arm, source, key, rows
                )
                summarize(key, a, obs, win, rows)
                sim[mode, arm] = a
                if mode == "D":
                    series[case + "_" + arm] = a.loc[EVAL]
        for arm in ARMS:
            for other in ["standard", "legacy"]:
                if other == "legacy" and arm == "legacy":
                    continue
                a = sim["D", arm]
                b = sim["S", arm] if other == "standard" else sim["D", "legacy"]
                for k in ["s", "r", "p", "d"]:
                    z = a[k] - b[k]
                    idx = z.abs().idxmax()
                    rows["pairs"].append(
                        {
                            "site": site,
                            "case": case,
                            "arm": arm,
                            "reference": other,
                            "field": k,
                            "date": idx.date(),
                            "distributed": a[k][idx],
                            "ref": b[k][idx],
                            "max_abs": abs(z[idx]),
                            "mean_abs": abs(z).mean(),
                            "sum_distributed": a[k].sum(),
                            "sum_ref": b[k].sum(),
                        }
                    )
    pd.concat(series, axis=1).to_parquet(work / f"{site}.parquet")
    return rows


def threshold_trace(work):
    """Follow the largest 1% D/S SWE separation back to the settling decision."""
    for mode in "DS":
        path = work / "784" / f"{mode}-hp-daily" / "pore-audit" / "hours.bin"
        z = np.memmap(path, dtype="<f8", mode="r").reshape(-1, 16)
        for a in z[(z[:, 0] >= 2019057) & (z[:, 0] <= 2019061)]:
            day, h, p, r, i0, l0, d0, m, i, l, d, c, _, out, _, _ = a
            cast = np.float64 if mode == "D" else np.float32
            rho = (cast(i0) + cast(l0)) * cast(1000) / cast(d0)
            yield {
                "site": 784,
                "mode": mode,
                "date": DATES[CODES.get_loc(day)].date(),
                "hour": int(h),
                "rho0_kg_m3": rho,
                "depth0_m": d0,
                "depth_m": d,
                "ice0_mm": 1000 * i0,
                "liquid0_mm": 1000 * l0,
                "p_mm": 1000 * p,
                "rain_mm": 1000 * r,
                "melt_mm": 1000 * m,
                "ice_mm": 1000 * i,
                "liquid_mm": 1000 * l,
                "capacity_mm": 1000 * c,
                "release_mm": 1000 * out,
            }


def bootstrap(y):
    draws = np.random.default_rng(20261225).integers(
        len(YEARS), size=(10000, len(YEARS))
    )
    for (mode, case), g in y.groupby(["mode", "case"]):
        z = g.groupby(["year", "arm"])[["abs_sum_mm", "n"]].sum().unstack()
        n = z.n.legacy.values
        refs = [("zero", "legacy"), ("pore", "legacy"), ("pore", "zero")]
        if case.startswith("hp-"):
            refs.extend([("zero", "rst-legacy"), ("pore", "rst-legacy")])
        for a, b in refs:
            control = (
                z.abs_sum_mm[b]
                if b != "rst-legacy"
                else y.loc[
                    (y["mode"] == mode)
                    & (y.case == case.replace("hp-", "rst-"))
                    & (y.arm == "legacy")
                ]
                .groupby("year")
                .abs_sum_mm.sum()
            )
            e = (z.abs_sum_mm[a] - control).values
            delta = e[draws].sum(axis=1) / n[draws].sum(axis=1)
            lo, hi = np.quantile(delta, [0.025, 0.975])
            yield {
                "mode": mode,
                "case": case,
                "arm": a,
                "reference": b,
                "mae_delta": e.sum() / n.sum(),
                "lo": lo,
                "hi": hi,
                "years_better": (e < 0).sum(),
            }


if __name__ == "__main__":
    work, root = map(Path, sys.argv[1:])
    with ProcessPoolExecutor(4) as pool:
        data = list(pool.map(station, [(work, root, s) for s in SITES.index]))
    tables = {
        k: pd.DataFrame([row for site in data for row in site[k]]) for k in data[0]
    }
    tables["settling"] = pd.DataFrame(threshold_trace(work))
    tables["paired_mae"] = pd.DataFrame(bootstrap(tables["annual"]))
    for k, t in tables.items():
        t.to_csv(HERE / (k + ".csv"), index=False, float_format="%.10g")
