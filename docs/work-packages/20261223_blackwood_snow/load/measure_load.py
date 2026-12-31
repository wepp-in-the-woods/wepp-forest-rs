"""Compare full runs, verify the analytic step and separate density and mass errors."""

import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd
from run_load import ARMS, HERE, KEYS, LAWS, SITES

# isort: split
import analyze as storage
import evaluate as prior
from measure import DATES, EVAL, WY, observations
from replay import CODES, windows

REFS = ["cutoff", "cold", "melt"]
ALL = [*REFS, *LAWS]


@contextmanager
def logs(fast, folder):
    # Both uncompressed fresh ledgers and archived zstd copies are accepted.
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / fast.name).symlink_to(fast)
        log = root / (fast.name + "-audit")
        log.mkdir()
        for name in ["hours.bin", "temperature.bin"]:
            raw = folder / name
            if raw.exists():
                (log / name).symlink_to(raw)
            else:
                subprocess.run(
                    ["zstd", "-dq", str(raw) + ".zst", "-o", log / name], check=True
                )
        yield root / fast.name, log


def audit(folder, sim, key, rows):
    a = np.memmap(folder / "hours.bin", dtype="<f8", mode="r").reshape(-1, 16)
    t = np.memmap(folder / "temperature.bin", dtype="<f8", mode="r").reshape(-1, 5)
    assert len(t) == len(a) and np.isfinite(t).all()
    air, start, pre, warm, end = t.T
    _, _, p, r, i0, l0, d0, m, i, liquid, d, _, _, out, _, _ = a.T
    date = DATES[CODES.get_indexer(a[::24, 0])]
    eps = np.finfo("f8" if key["mode"] == "D" else "f4").eps
    active = i0 > 0
    snow = p - r
    mass = 1000 * (i0 + l0)
    inv = np.divide(1.0, d0, out=np.zeros_like(d0), where=active)
    rho = mass * inv
    stress = 9.80665 * mass / 2
    # Thermal diagnostic has its own sensible heat ledger. No energy is
    # credited to the separate Forest melt calculation.
    assert (start[1:] == end[:-1]).all() and not end[i == 0].any()
    assert (pre <= 0).all() and (end <= 0).all() and ((warm >= 0) & (warm <= 1)).all()
    cooling = np.divide(
        2 * 0.24 * 3600 * inv, 2100000 * i0, out=np.zeros_like(i), where=active
    )

    def temperature(h):
        return np.minimum(0, air + (start - air) * np.exp(-h * cooling))

    assert max(abs(pre - temperature(1))) <= 128 * np.finfo(float).eps * max(abs(air))
    q = 2100000
    heat_err = q * (i * end - (i0 - m) * pre - snow * np.minimum(0, air))
    assert (
        abs(heat_err) <= 32 * eps * q * (abs(i * end) + abs(i0 * pre) + p * abs(air))
    ).all()

    # Independent check in exp(b*rho) coordinates, without log1p or a
    # density ratio. The no-pack branch is handled by zero stress.
    def after(density, temperature, phi, seconds):
        gain = (
            0.023
            * 250
            * stress
            * seconds
            / 7622370
            * (1 + 60 * phi)
            * np.exp(0.1 * temperature)
        )
        return np.log(np.exp(0.023 * density) + gain) / 0.023

    cold = key["law"] == "creep"
    wet = l0 * inv
    settled = after(rho, start if cold else 0.0, wet, 3600)
    compact = np.divide(mass, settled, out=np.zeros_like(mass), where=active)
    assert (compact <= d0 * (1 + 16 * eps)).all()
    closing = (compact + 10 * snow) * np.divide(
        i0 - m + snow, i0 + snow, out=np.zeros_like(i), where=i0 + snow > 0
    )
    gap = abs(closing - d)
    assert (gap <= 64 * eps * (d0 + 10 * p)).all(), (key, max(gap))
    # Local sensitivity only. Refresh temperature and liquid fraction halfway
    # through the SAME settling step, holding mass fixed and exchange separate.
    half = after(rho, start if cold else 0.0, wet, 1800)
    half_wet = np.divide(l0 * half, mass, out=np.zeros_like(mass), where=active)
    twice = after(half, temperature(0.5) if cold else 0.0, half_wet, 1800)
    delta = (
        abs(compact - np.divide(mass, twice, out=np.zeros_like(mass), where=active))
        * 1000
    )
    j = delta.argmax()
    change = (d0 - compact) * 1000
    k = change.argmax()
    rows["audit"][-1].update(
        peak_date=date[k // 24].date(),
        peak_hour=k % 24 + 1,
        peak_open_m=d0[k],
        peak_rho=rho[k],
        peak_ice_c=start[k],
        peak_input_mm=p[k] * 1000,
        peak_close_m=d[k],
        max_geometry_m=gap.max(),
        max_heat_j_m2=max(abs(heat_err)),
        mean_split_mm=delta[active].mean(),
        p99_split_mm=np.quantile(delta[active], 0.99),
        max_split_mm=delta[j],
        split_date=date[j // 24].date(),
        split_hour=j % 24 + 1,
        peak_stress_pa=stress.max(),
        peak_shorten_mm=change.max(),
        max_mixed_density=settled.max(),
        cold_melt_mm=m[pre < 0].sum() * 1000,
    )
    sel = np.repeat(date.isin(EVAL), 24)
    for month in [0, 3, 4, 5]:
        take = sel if not month else sel & np.repeat(date.month == month, 24)
        pack = take & active
        cold_pack = take & (pre < 0)
        rows["temperature"].append(
            dict(
                **key,
                month=month,
                pack_h=pack.sum(),
                mean_ice_c=start[pack].mean(),
                warm_h=warm[take].sum(),
                partial_h=(take & (warm > 0) & (warm < 1)).sum(),
                melt_mm=m[take].sum() * 1000,
                cold_melt_mm=m[cold_pack].sum() * 1000,
                melt_warming_mj=-2.1 * (m[take] * pre[take]).sum(),
                liquid_h=(take & (liquid > 0)).sum(),
                cold_liquid_h=(take & (liquid > 0) & (end < 0)).sum(),
                cold_rain_mm=r[cold_pack].sum() * 1000,
                max_cold_mj=(-2.1 * i[take] * end[take]).max(),
                max_abs_j=abs(heat_err[take]).max(),
            )
        )
    sim.loc[date, "shrink"] = change.reshape(-1, 24).sum(axis=1)
    sim.loc[date, "temp"] = np.where(i[23::24] > 0, end[23::24], np.nan)
    if key["site"] == 784 and key["case"] == "hp-daily" and key["arm"] == "pore":
        for k in np.flatnonzero((a[:, 0] >= 2019057) & (a[:, 0] <= 2019061)):
            rows["trace"].append(
                dict(
                    **key,
                    date=date[k // 24].date(),
                    hour=k % 24 + 1,
                    opening_m=d0[k],
                    rho_kg_m3=rho[k],
                    stress_pa=stress[k],
                    ice_c=start[k],
                    wet=wet[k],
                    settling_mm=change[k],
                    release_mm=out[k] * 1000,
                    depth_m=d[k],
                )
            )


def monthly(site, case, arm, obs, sim):
    shared = (obs.s > 0) & (obs.d > 0)
    for a in sim.values():
        shared &= (a.s > 0) & (a.d > 0)
    for month in range(13):
        select = obs.index.month == month if month else obs.d.notna()
        keep = select & shared
        o = obs[keep]
        for law, x in sim.items():
            error = x.d[select] - obs.d[select]
            a = x[keep]
            density = a.s / a.d
            observed = o.s / o.d
            implied = o.s / density
            yield {
                "site": site,
                "case": case,
                "arm": arm,
                "month": month,
                "law": law,
                "n": error.count(),
                "mae_m": abs(error).mean(),
                "bias_m": error.mean(),
                "common": len(o),
                "obs_rho": observed.median(),
                "rho": density.median(),
                "rho_delta": (density - observed).median(),
                "snow_mae_m": abs(a.d - o.d).mean(),
                "at_obs_swe_mae_m": abs(implied - o.d).mean(),
                "at_obs_swe_bias_m": (implied - o.d).mean(),
            }


def one_case(args):
    work, stations, previous, site, case = args
    rows = {
        k: []
        for k in [
            "metrics",
            "annual",
            "audit",
            "balance",
            "windows",
            "events",
            "pairs",
            "temperature",
            "trace",
            "depth",
            "seasonal",
        ]
    }
    obs = (
        observations(site)
        .reindex(DATES)
        .rename(columns={"obs_swe": "s", "obs_depth": "d"})
    )
    win = windows(stations, site)
    source = pd.read_parquet(stations / str(site) / "daily.cli.parquet").precip_mm.sum()
    archive = pd.read_parquet(previous / f"{site}-{case}.parquet")
    records = {"obs": obs.loc[EVAL, ["s", "d"]]}
    for arm in ARMS:
        daily = {law: archive[arm + "_" + law] for law in REFS}
        for mode in "DS":
            for law in LAWS:
                key = {"site": site, "case": case, "mode": mode, "law": law, "arm": arm}
                path = Path(law) / str(site) / (mode + "-" + case) / arm
                folder = (previous if law == "tracked" else work) / path
                with logs(work / path, folder.with_name(arm + "-audit")) as (fast, log):
                    x = storage.load(fast, source, key, rows)
                    if law == "tracked":
                        prior.geometry(log, x, key, rows)
                    else:
                        audit(log, x, key, rows)
                storage.summarize(key, x, obs, win, rows)
                error = (x.d.loc[EVAL] - obs.d.loc[EVAL]).abs()
                for y, g in error.groupby(WY):
                    rows["depth"].append(
                        dict(**key, year=y, n=g.count(), abs_sum_m=g.sum())
                    )
                if mode == "D":
                    daily[law] = x
                    if law == "tracked":
                        pd.testing.assert_frame_equal(
                            x.loc[EVAL, ["s", "d", "r"]],
                            archive[arm + "_tracked"][["s", "d", "r"]],
                            check_exact=True,
                            check_freq=False,
                        )
                refs = (
                    ["standard"]
                    if mode == "S"
                    else ([] if law == "tracked" else ["tracked"])
                )
                if law == "creep" and mode == "D":
                    refs.append("isothermal")
                for ref in refs:
                    left, right = (daily[law], x) if mode == "S" else (x, daily[ref])
                    for field in ["d", "s", "p", "r", "snow", "melt_mm", "liq"]:
                        delta = abs(left[field] - right[field])
                        j = delta.idxmax()
                        rows["pairs"].append(
                            {
                                "site": site,
                                "case": case,
                                "law": law,
                                "arm": arm,
                                "ref": ref,
                                "field": field,
                                "date": j.date(),
                                "max_abs": delta[j],
                                "distributed": left[field][j],
                                "reference": right[field][j],
                                "mean_abs": delta.mean(),
                                "total": left[field].sum(),
                                "ref_total": right[field].sum(),
                            }
                        )
        score = {law: x.loc[EVAL] for law, x in daily.items()}
        rows["seasonal"].extend(monthly(site, case, arm, records["obs"], score))
        for law, x in score.items():
            records[arm + "_" + law] = x
    pd.concat(records, axis=1).to_parquet(work / f"{site}-{case}.parquet")
    print(site, case, "verified", flush=True)
    return rows


def contrasts(t):
    rng = np.random.default_rng(20261225)
    for metric, k, col in [
        ("swe_mm", "annual", "abs_sum_mm"),
        ("depth_m", "depth", "abs_sum_m"),
    ]:
        old = pd.read_csv(HERE.parent / "compaction" / (k + ".csv"))
        data = pd.concat([t[k], old[old.law.isin(REFS)]])
        for (mode, arm, case), g in data.groupby(["mode", "arm", "case"]):
            z = g.groupby(["year", "law"])[["n", col]].sum().unstack()
            z = z[z.n.creep > 0]
            draws = rng.integers(len(z), size=(10000, len(z)))
            n = z.n.creep.values
            for ref in ALL[:-1]:
                delta = (z[col].creep - z[col][ref]).values
                y = delta[draws].sum(axis=1) / n[draws].sum(axis=1)
                lo, hi = np.quantile(y, [0.025, 0.975])
                yield {
                    "metric": metric,
                    "mode": mode,
                    "arm": arm,
                    "case": case,
                    "ref": ref,
                    "years": len(z),
                    "better": sum(delta < 0),
                    "delta": delta.sum() / n.sum(),
                    "lo": lo,
                    "hi": hi,
                }


if __name__ == "__main__":
    work, stations, previous = (Path(p).resolve() for p in sys.argv[1:])
    with ProcessPoolExecutor(5) as pool:
        parts = list(
            pool.map(
                one_case,
                [(work, stations, previous, s, k) for s in SITES.index for k in KEYS],
            )
        )
    t = {k: pd.DataFrame([r for group in parts for r in group[k]]) for k in parts[0]}
    t["contrasts"] = pd.DataFrame(contrasts(t))
    for k, d in t.items():
        d.to_csv(HERE / (k + ".csv"), index=False, float_format="%.10g")
