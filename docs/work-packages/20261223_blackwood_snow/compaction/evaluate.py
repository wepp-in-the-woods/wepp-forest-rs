"""Independent hourly geometry and ice-temperature checks and paired station scores."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from replay_compaction import ARMS, HERE, KEYS, LAWS, SITES

# isort: split
import analyze as storage
from measure import DATES, EVAL, WY, observations
from replay import CODES, windows

ALL = [*LAWS, "tracked"]


def geometry(path, sim, key, rows):
    a = np.memmap(path / "hours.bin", dtype="<f8", mode="r").reshape(-1, 16)
    _, _, p, r, i0, _, d0, m, i, l, d, _, _, _, _, _ = a.T
    eps = np.finfo("f8" if key["mode"] == "D" else "f4").eps
    law = key["law"]
    rho = np.divide(1000 * (i0 + a[:, 5]), d0, out=np.zeros(len(p)), where=d0 > 0)
    snow = p - r
    time = np.ones(len(a)) if law == "melt" else np.zeros(len(a))
    if law == "tracked":
        t = np.memmap(path / "temperature.bin", dtype="<f8", mode="r").reshape(-1, 5)
        air, opening, pre, time, end = t.T
        assert len(t) == len(a) and np.isfinite(t).all()
        assert (opening[1:] == end[:-1]).all() and not end[i == 0].any()
        assert (
            (end <= 0).all()
            and (pre <= 0).all()
            and (time >= 0).all()
            and (time <= 1).all()
        )
        active = i0 > 0
        inv_tau = np.divide(
            2 * 0.24 * 3600, 2100000 * i0 * d0, out=np.zeros(len(i)), where=active
        )
        predicted = np.minimum(0, air + (opening - air) * np.exp(-inv_tau))
        assert np.max(abs(pre - predicted)) < 128 * np.finfo(float).eps * max(abs(air))
        # Budget for cold content of the ice alone, positive below freezing.
        initial = -2100000 * i0 * opening
        exchange = 2100000 * i0 * (pre - opening)
        added = -2100000 * snow * np.minimum(0, air)
        removed = -2100000 * m * pre
        close = -2100000 * i * end
        err = initial - exchange + added - removed - close
        scale = (
            initial + abs(exchange) + added + removed + close + 2100000 * p * abs(air)
        )
        assert (abs(err) <= 32 * eps * scale).all(), (key, max(abs(err)))
        dates = DATES[CODES.get_indexer(a[::24, 0])]
        sim.loc[dates, "temp"] = np.where(i[23::24] > 0, end[23::24], np.nan)
        sim.loc[dates, "cold_mj"] = close[23::24] / 1e6
        sim.loc[dates, "warm_h"] = time.reshape(-1, 24).sum(axis=1)
        sel = np.repeat(dates.isin(EVAL), 24)
        for month in [0, 3, 4, 5]:
            take = sel if not month else sel & np.repeat(dates.month == month, 24)
            pack = take & active
            cold = take & (pre < 0)
            rows["temperature"].append(
                dict(
                    **key,
                    month=month,
                    pack_h=pack.sum(),
                    mean_ice_c=opening[pack].mean(),
                    warm_h=time[take].sum(),
                    partial_h=(take & (time > 0) & (time < 1)).sum(),
                    melt_mm=1000 * m[take].sum(),
                    cold_melt_mm=1000 * m[cold].sum(),
                    melt_warming_mj=removed[take].sum() / 1e6,
                    liquid_h=(take & (l > 0)).sum(),
                    cold_liquid_h=(take & (l > 0) & (end < 0)).sum(),
                    cold_rain_mm=1000 * r[cold].sum(),
                    max_cold_mj=close[take].max() / 1e6,
                    max_abs_j=abs(err[take]).max(),
                )
            )
    # Independent density update, then add fresh volume and shorten as ice melts.
    settled = rho.copy()
    for limit, h in [(300, 1 - time), (500, time)]:
        settled = np.maximum(settled, limit + (settled - limit) * np.exp(-h / 200))
    compact = d0 * np.divide(rho, settled, out=np.zeros(len(d)), where=settled > 0)
    assert (compact <= d0).all()
    predicted = (compact + 10 * snow) * np.divide(
        i0 - m + snow, i0 + snow, out=np.zeros(len(i)), where=i0 + snow > 0
    )
    gap = abs(predicted - d)
    assert (gap <= 64 * eps * (d0 + 10 * p)).all(), (key, max(gap))
    rows["audit"][-1]["max_geometry_m"] = gap.max()


def site_run(args):
    work, stations, controls, site, case = args
    rows = {
        n: []
        for n in [
            "metrics",
            "annual",
            "audit",
            "balance",
            "pairs",
            "windows",
            "events",
            "temperature",
            "depth",
        ]
    }
    obs = (
        observations(site)
        .reindex(DATES)
        .rename(columns={"obs_swe": "s", "obs_depth": "d"})
    )
    win = windows(stations, site)
    source = pd.read_parquet(stations / str(site) / "daily.cli.parquet").precip_mm.sum()
    records = {"obs": obs.loc[EVAL, ["s", "d"]]}
    for arm in ARMS:
        sim = {}
        for mode in "DS":
            for law in ALL:
                key = {"site": site, "mode": mode, "case": case, "arm": arm, "law": law}
                root = controls if law == "cutoff" else work / law
                path = root / str(site) / (mode + "-" + case) / arm
                x = storage.load(path, source, key, rows)
                if law != "cutoff":
                    geometry(path.with_name(arm + "-audit"), x, key, rows)
                storage.summarize(key, x, obs, win, rows)
                sim[mode, law] = x
                if mode == "D":
                    records[arm + "_" + law] = x.loc[EVAL]
                delta = x.d.loc[EVAL] - obs.d.loc[EVAL]
                for yr, h in delta.groupby(WY):
                    rows["depth"].append(
                        dict(**key, year=yr, n=h.count(), abs_sum_m=abs(h).sum())
                    )
        for law in ALL:
            x = sim["D", law]
            for reference in ["standard", "cutoff"]:
                if reference == law:
                    continue
                y = sim["S", law] if reference == "standard" else sim["D", "cutoff"]
                for field in ["d", "s", "r", "p", "melt_mm", "snow"]:
                    diff = abs(x[field] - y[field])
                    idx = diff.idxmax()
                    rows["pairs"].append(
                        {
                            "site": site,
                            "arm": arm,
                            "case": case,
                            "law": law,
                            "ref": reference,
                            "field": field,
                            "date": idx.date(),
                            "max_abs": diff[idx],
                            "d_value": x[field][idx],
                            "ref_value": y[field][idx],
                            "mean_abs": diff.mean(),
                            "total": x[field].sum(),
                            "ref_total": y[field].sum(),
                        }
                    )
    pd.concat(records, axis=1).to_parquet(work / f"{site}-{case}.parquet")
    print(site, case, "verified", flush=True)
    return rows


def bootstrap(t):
    rng = np.random.default_rng(20261225)
    for metric, frame, col in [
        ("swe_mm", t["annual"], "abs_sum_mm"),
        ("depth_m", t["depth"], "abs_sum_m"),
    ]:
        for (mode, arm, case), g in frame.groupby(["mode", "arm", "case"]):
            b = g.groupby(["year", "law"])[["n", col]].sum().unstack()
            b = b[b.n.cutoff > 0]
            draws = rng.integers(len(b), size=(10000, len(b)))
            n = b.n.cutoff.values
            for law in ALL[1:]:
                diff = (b[col][law] - b[col].cutoff).values
                z = diff[draws].sum(axis=1) / n[draws].sum(axis=1)
                lo, hi = np.quantile(z, [0.025, 0.975])
                yield {
                    "metric": metric,
                    "mode": mode,
                    "arm": arm,
                    "case": case,
                    "law": law,
                    "years": len(b),
                    "better": sum(diff < 0),
                    "mae_delta": diff.sum() / n.sum(),
                    "lo": lo,
                    "hi": hi,
                }


if __name__ == "__main__":
    work, stations, controls = map(Path, sys.argv[1:4])
    with ProcessPoolExecutor(6) as pool:
        parts = list(
            pool.map(
                site_run,
                [(work, stations, controls, s, k) for s in SITES.index for k in KEYS],
            )
        )
    t = {k: pd.DataFrame([r for a in parts for r in a[k]]) for k in parts[0]}
    t["paired_mae"] = pd.DataFrame(bootstrap(t))
    t["settling"] = pd.DataFrame(
        dict(**a, law=law)
        for law in ALL
        for a in storage.threshold_trace(controls if law == "cutoff" else work / law)
    )
    for k, frame in t.items():
        frame.to_csv(HERE / (k + ".csv"), index=False, float_format="%.10g")
