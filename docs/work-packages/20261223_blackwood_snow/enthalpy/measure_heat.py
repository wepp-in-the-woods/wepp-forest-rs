"""Reconstruct hourly enthalpy, phase, and liquid delivery on full station histories."""

import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from build_heat import HERE

sys.path.insert(0, str(HERE.parent / "mixing"))

# isort: split
from measure_load import CODES, DATES, KEYS, SITES, observations, storage
from mixing import ledger
from replay import windows
from run_heat import ARMS

C = 2.1 / 333.4
MAIN = "hp-daily"


def divide(x, y):
    return np.divide(x, y, out=np.zeros_like(y), where=y != 0)


def energy(a, t, key, stats):
    _, _, p, r, i0, l0, _, m, i, l, _, _, _, out, _, _ = a.T
    air, start, end, q, k, rain_heat, freeze, excess, unused, cold_h, snow = t.T
    eps = np.finfo("f8" if key["mode"] == "D" else "f4").eps
    assert np.array_equal(start[1:], end[:-1]) and start[0] == 0.0
    assert (end <= 0).all() and (end > -273.15).all() and (k > 0).all()
    assert not end[(i == 0) | (l > 0)].any()
    # Bare rain bypasses snow with its original signed sensible heat.
    bare = (i0 + snow) == 0
    assert np.array_equal(excess[bare], rain_heat[bare])
    assert (
        (freeze >= 0).all()
        and (excess[i0 + snow > 0] >= 0).all()
        and ((cold_h >= 0) & (cold_h <= 1)).all()
    )
    assert (abs(snow + r - p) <= 2 * eps * p).all()
    # Independently partition total enthalpy relative to ice at 0 C.
    mass = i0 + l0 + r + snow
    incoming = C * snow * np.minimum(0, air) + rain_heat
    h = l0 + C * i0 * start + r + incoming
    covered = i0 + snow > 0
    active = covered & (h < mass)
    # Time in the cold regime computed from enthalpy, including crossing
    # from a partially liquid pack to all ice during negative exposure.
    tau = divide(C * mass, k)
    initial = np.minimum(h, 0)
    span = np.where(q < 0, np.clip(1 + divide(np.maximum(h, 0), q), 0, 1), 0.0)
    span = np.where((q == 0) & (h < 0), 1.0, span)
    span = np.where(
        (q > 0) & (h < 0),
        np.minimum(1, tau * np.log1p(divide(-initial, tau * np.maximum(q, 0)))),
        span,
    )
    span = np.where(active, span, 0.0)
    # Stable closed integral of (q-k*T), in water-equivalent metres.
    exchange = (tau * q - initial) * -np.expm1(-divide(span, tau))
    potential = np.where(active, exchange + q * (1 - span), 0.0)
    saved = np.where(covered, np.minimum(mass, h + potential), r)
    expected = np.clip(saved, 0, mass)
    excess_ref = np.where(covered, np.maximum(h - mass, 0), rain_heat)
    unused_ref = np.where(
        covered, np.where(active, np.maximum(h + potential - mass, 0), q), 0.0
    )
    absorbed = potential - np.where(active, unused, 0.0)
    residual = h + absorbed - excess - (l + out + C * i * end)
    # Recover both nonnegative transfers through the intermediate liquid
    # stock, so equal spurious melt and freeze cannot cancel in the balance.
    contacted = np.where(covered, np.clip(h, 0, mass), r)
    first = contacted - (l0 + r)
    second = expected - contacted
    # Scale by stock and forcing. Temperature and contact time are f64
    # even with f32 stocks. Test time through its heat effect near q=0.
    tol = 64 * eps * (mass + abs(q) + abs(h) + abs(incoming) + abs(initial))
    for field, diff in [
        ("heat", residual),
        ("gross_freeze", freeze - np.maximum(-first, 0) - np.maximum(-second, 0)),
        ("gross_melt", m - np.maximum(first, 0) - np.maximum(second, 0)),
        ("liquid", l + out - expected),
        ("cold", C * i * end - np.minimum(saved, 0)),
        ("unused", unused - unused_ref),
        ("excess", excess - excess_ref),
        ("span", (span - cold_h) * q),
    ]:
        assert (abs(diff) <= tol).all(), (
            key,
            field,
            abs(diff).max(),
            a[np.argmax(abs(diff) - tol), :2],
        )
        stats[field + "_max_mm"] = abs(diff).max() * 1000
    stats.update(
        heat_input_mm=incoming.sum() * 1000,
        heat_contact_mm=absorbed.sum() * 1000,
        export_sensible_mm=excess.sum() * 1000,
        unused_mm=unused.sum() * 1000,
        initial_enthalpy_mm=(l0[0] + C * i0[0] * start[0]) * 1000,
        terminal_enthalpy_mm=(l[-1] + C * i[-1] * end[-1]) * 1000,
        latent_rain_mm=r.sum() * 1000,
        latent_delivery_mm=out.sum() * 1000,
        min_ice_c=end.min(),
        freezing_hours=(freeze > 0).sum(),
        gross_both_hours=((m > 0) & (freeze > 0)).sum(),
        heat_sum_mm=residual.sum() * 1000,
    )
    return {
        "air": air,
        "temp": end,
        "frozen": freeze,
        "snow": snow,
        "heat": absorbed,
        "incoming": incoming,
        "excess": excess,
        "unused": unused,
        "cold": -C * i * end,
    }


def audit(folder, sim, key, rows, work):
    stats = key.copy()
    z = ledger(folder, "hours", 16, stats)
    thermal = key["law"] == "thermal"
    t = ledger(folder, "temperature", 11 if thermal else 5, stats)
    dates = CODES.get_indexer(z[:, 0, 0])
    assert len(t) == len(z) and min(dates) >= 0 and np.all(np.diff(dates) > 0)
    assert (
        (z[:, :, 0] == z[:, 0:1, 0]).all()
        and (z[:, :, 1] == np.arange(1, 25)).all()
        and z.min() >= 0
    )
    t = t.reshape(-1, t.shape[-1])
    a = z.reshape(-1, 16)
    _, _, p, r, i0, l0, d0, m, i, l, d, cap, _, out, rout, _ = a.T
    for before, after in [(i0, i), (l0, l), (d0, d)]:
        assert not before[0] and (before[1:] == after[:-1]).all()
    assert not i[23::24][:-1][np.diff(dates) > 1].any()
    assert ((i > 0) == (d > 0)).all() and not l[i == 0].any()
    assert (r <= p).all() and (rout <= r).all() and (l <= cap).all()
    eps = np.finfo("f8" if key["mode"] == "D" else "f4").eps
    vals = (
        energy(a, t, key, stats)
        if thermal
        else {
            "snow": p - r,
            "frozen": np.zeros_like(i),
            "air": t[:, 0],
            "temp": t[:, 4],
        }
    )
    freeze = vals["frozen"]
    # Check the component stocks separately. No residual can disappear
    # into an unreported water sink at depletion.
    scale = i0 + l0 + p
    for field, v in [
        ("water", scale - i - l - out),
        ("ice", i0 + vals["snow"] + freeze - i - m),
        ("liquid", l0 + r + m - freeze - l - out),
    ]:
        assert (abs(v) <= 32 * eps * scale).all(), (key, field, abs(v).max())
        stats[field + "_residual_mm"] = abs(v).max() * 1000
    room = np.minimum(
        (d - i / 0.917) * (0.01 if key["arm"] == "pore" else 0.0), 0.522 * d - i
    ).clip(min=0)
    assert (abs(cap - room) <= 32 * eps * d).all()
    assert (
        abs(l - np.minimum(l0 + r + m - freeze, room)) <= 32 * eps * (scale + d)
    ).all()
    assert (i <= 0.917 * d * (1 + 16 * eps)).all()
    stats.update(
        hours=len(i),
        max_rho=1000 * divide(i + l, d).max(),
        above_522=(i + l > 0.522 * d * (1 + 16 * eps)).sum(),
    )
    if stats["above_522"]:
        k = np.flatnonzero(i + l > 0.522 * d * (1 + 16 * eps))[0]
        stats.update(
            first_dense_day=int(a[k, 0]),
            first_dense_hour=int(a[k, 1]),
            first_dense_ice_mm=i[k] * 1000,
            first_dense_depth_mm=d[k] * 1000,
            first_dense_freeze_mm=freeze[k] * 1000,
        )
    rows["audit"].append(stats)
    idx = DATES[dates]

    def total(v):
        return v.reshape(-1, 24).sum(axis=1) * 1000

    for name, target in [
        ("s", (i + l)[23::24] * 1000),
        ("p", total(p)),
        ("r", total(out)),
    ]:
        v = abs(sim.loc[idx, name].values - target)
        assert (v <= (np.finfo("f4").eps + 32 * eps) * target).all(), (
            key,
            name,
            v.max(),
        )
    sim["dispatch"] = sim.index.isin(idx)
    assert (sim.loc[~sim.dispatch, "s"] == 0).all()
    sim["rain"] = sim.p
    sim.loc[idx, "rain"] = total(r)
    sim["liq"] = 0.0
    sim.loc[idx, "liq"] = l[23::24] * 1000
    sim.loc[idx, "temp"] = np.where(i[23::24] > 0, vals["temp"][23::24], np.nan)
    sim["melt_mm"] = 0.0
    sim.loc[idx, "melt_mm"] = total(m)
    for field, value in vals.items():
        if field in ("temp", "air"):
            continue
        sim[field] = 0.0
        sim.loc[idx, field] = value[23::24] * 1000 if field == "cold" else total(value)
    if key["case"] == MAIN and key["mode"] == "D":
        clock = pd.DataFrame(
            dict(
                code=a[:, 0].astype(int),
                hour=a[:, 1].astype(int),
                ice0=i0,
                liq0=l0,
                rain=r,
                melt=m,
                ice=i,
                liq=l,
                release=out,
                **vals,
            )
        )
        clock.to_parquet(
            work / f"{key['site']}-{key['law']}-{key['arm']}.parquet", index=False
        )


def series(folder, source, key, rows):
    t = pd.read_parquet(folder / "out/interchange/H.wat.parquet")
    assert len(t) == len(DATES) and (t.OFE == 1).all()
    assert (t.year == DATES.year).all() and (t.julian == DATES.day_of_year).all()
    depth, rho = storage.snow_fields((folder / "out/H195.hbp").read_bytes(), 1).T
    t.index = DATES
    sim = pd.DataFrame(
        {
            "s": t["Snow-Water"],
            "p": t.P,
            "r": t.RM,
            "d": depth,
            "runoff": t.Q,
            "lat": t.latqcc,
            "deep": t.Dp,
        }
    )
    assert sim[["s", "p", "r", "d"]].ge(0).all().all()
    u = np.finfo("f4").eps.item() / 2
    err = abs(sim.s - depth * rho)
    assert (err <= (1 / (1 - u) ** 4 - 1) * sim.s + 0.5e-9 * rho).all()
    residual = sim.p - sim.r - sim.s.diff().fillna(sim.s)
    checks = storage.re.findall(
        r"max_signed_m3=(\S+) bound_m3=(\S+)", (folder / "run0.log").read_text()
    )
    assert len(checks) == (5 if key["mode"] == "D" else 0)
    assert all(abs(float(x)) <= float(y) for x, y in checks)
    rows["balance"].append(
        dict(
            **key,
            checks=len(checks),
            source_mm=source,
            received_mm=sim.p.sum(),
            released_mm=sim.r.sum(),
            terminal_mm=sim.s.iloc[-1],
            balance_mm=residual.sum(),
            max_day_mm=residual.abs().max(),
            date=residual.abs().idxmax().date(),
            max_hbp_mm=err.max(),
        )
    )
    return sim


def study(args):
    work, stations, previous, site, case = args
    rows = defaultdict(list)
    obs = (
        observations(site)
        .reindex(DATES)
        .rename(columns={"obs_swe": "s", "obs_depth": "d"})
    )
    win = windows(stations, site)
    src = pd.read_parquet(stations / str(site) / "daily.cli.parquet").precip_mm.sum()
    output = {"obs": obs[["s", "d", "obs_p"]]}
    for arm in ARMS:
        for law in ["creep", "thermal"]:
            pair = {}
            for mode in "DS":
                key = {"site": site, "case": case, "mode": mode, "law": law, "arm": arm}
                rel = Path(law) / str(site) / (mode + "-" + case)
                x = series(work / rel / arm, src, key, rows)
                audit(
                    (previous if law == "creep" else work) / rel / (arm + "-audit"),
                    x,
                    key,
                    rows,
                    work,
                )
                storage.summarize(key, x, obs, win, rows)
                pair[mode] = x
            for field in ["s", "r", "p", "d", "snow", "melt_mm", "frozen", "runoff"]:
                d, s = (pair[k][field] for k in "DS")
                diff = abs(d - s)
                pos = diff.idxmax()
                rows["pairs"].append(
                    {
                        "site": site,
                        "case": case,
                        "law": law,
                        "arm": arm,
                        "field": field,
                        "date": pos.date(),
                        "maximum": diff.max(),
                        "distributed": d[pos],
                        "standard": s[pos],
                        "sum_d": d.sum(),
                        "sum_s": s.sum(),
                    }
                )
            output[law + "_" + arm] = pair["D"]
    pd.concat(output, axis=1).to_parquet(work / f"{site}-{case}.parquet")
    print(site, case, "verified", flush=True)
    return rows


if __name__ == "__main__":
    paths = [Path(x).resolve() for x in sys.argv[1:4]]
    with ProcessPoolExecutor(6) as pool:
        results = list(
            pool.map(
                study,
                [
                    (*paths, s, k)
                    for k in [MAIN, *[u for u in KEYS if u != MAIN]]
                    for s in SITES.index
                ],
            )
        )
    for name in results[0]:
        pd.DataFrame(row for job in results for row in job[name]).to_csv(
            HERE / (name + ".csv"), index=False, float_format="%.10g"
        )
