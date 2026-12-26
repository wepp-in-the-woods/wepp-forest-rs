"""Independent snow mass, heat and phase checks. Score identical observation dates."""

import sys
from collections import defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from weather import HERE, KEYS, SITES

# isort: split
from measure_heat import CODES, DATES, C, observations
from measure_load import EVAL, WY, storage

ARMS = ["same_drain", "drain", "same_contact", "contact"]
HISTORY = ["gate", "bulk", "drain", "contact"]
MAIN = "hp-daily"
DATES_OBS = DATES.isin(EVAL)
SCORED = np.repeat(DATES_OBS, 24)


def load(work, site, mode, case):
    path = work / str(site) / (mode + "-" + case)

    def data(name, *shape):
        return np.memmap(path / (name + ".bin"), dtype="<f8", mode="r").reshape(
            len(DATES) * 24, *shape
        )

    return (
        data("hours", 16),
        data("temperature", 12),
        data("trial", 4, 16),
        data("reference", 2),
    )


def lag(x):
    return np.r_[0.0, x[:-1]]


def total(x):
    return x.reshape(-1, 24).sum(axis=1) * 1000


def audit(block, h, t, bypass, key):
    (
        ice,
        depth,
        temp,
        out,
        melt,
        freeze,
        excess,
        unused,
        contact,
        returning,
        g,
        ripe,
        skin,
        inner,
        warm,
        _settle,
    ) = block.T
    air, q, rheat, snow = t[:, 0], t[:, 3], t[:, 5], t[:, 10]
    if key["arm"].startswith("same"):
        before, initial = h[:, 4], t[:, 1]
    else:
        before, initial = lag(ice), lag(temp)
    rain = h[:, 3]
    eps = np.finfo("f8" if key["mode"] == "D" else "f4").eps
    size = before + h[:, 2]
    assert np.isfinite(block).all()
    assert ((ice > 0) == (depth > 0)).all() and not temp[ice == 0].any()
    assert ((temp <= 0) & (temp > -273.15) & (skin <= 0)).all()
    # Warm rain can exhaust the pack before a negative atmospheric term applies.
    left = unused < 0
    assert (
        (g[left] == 0)
        & (ice[left] == 0)
        & (contact[left] == 0)
        & (unused[left] == q[left])
        & (excess[left] >= 0)
    ).all()
    assert (block[:, [0, 1, 3, 4, 5, 9, 10, 11, 14]] >= 0).all()
    assert (warm + ripe <= 1 + 16 * eps).all()
    assert (ice <= 0.917 * depth * (1 + 16 * eps)).all()
    if key["arm"].endswith("contact"):
        assert not temp[out > 0].any()
    else:
        assert not returning.any()
    incoming = C * snow * np.minimum(air, 0.0) + rain + rheat
    energy = C * before * initial + incoming + contact - excess - C * ice * temp - out
    water = before + h[:, 2] - out - ice
    solid = before + snow + freeze - melt - ice
    liquid = rain + melt - freeze - out
    for v in [water, solid, liquid]:
        assert (abs(v) <= 32 * eps * size).all(), (key, abs(v).max())
    assert (
        abs(energy) <= 64 * eps * (size + abs(q) + abs(contact) + abs(incoming))
    ).all(), (key, abs(energy).max())
    # Independent projection of departing surface water onto remaining debt.
    frozen_expected = np.minimum(out + returning, -C * (ice - returning) * inner)
    if key["arm"].endswith("contact"):
        assert (abs(frozen_expected - returning) <= 32 * eps * size).all()
    # Never silently reset residual snow where the host bypassed winter.
    outside = np.repeat(bypass, 24)
    sel = SCORED
    dense = ice > 0.522 * depth * (1 + 16 * eps)
    first = np.flatnonzero(dense)
    return {
        **key,
        "hours": len(h),
        "max_water_mm": 1000 * abs(water).max(),
        "heat_sum_mm": 1000 * energy.sum(),
        "max_ice_mm": 1000 * abs(solid).max(),
        "max_liquid_mm": 1000 * abs(liquid).max(),
        "max_heat_mm": 1000 * abs(energy).max(),
        "min_bulk_c": temp.min(),
        "max_density": 1000
        * np.divide(ice, depth, out=np.zeros_like(ice), where=ice > 0).max(),
        "dense_hours": dense.sum(),
        "first_dense": int(h[first[0], 0]) if len(first) else None,
        "first_dense_hour": int(h[first[0], 1]) if len(first) else None,
        "bypass_ice_hours": (outside & (before > 0)).sum(),
        "bypass_ice_loss_mm": 1000 * out[outside].sum(),
        "melt_mm": 1000 * melt[sel].sum(),
        "refreeze_mm": 1000 * freeze[sel].sum(),
        "through_cold_mm": 1000 * out[sel & (temp < 0)].sum(),
        "contact_freeze_mm": 1000 * returning[sel].sum(),
        "terminal_mm": 1000 * ice[-1],
        "unused_mm": 1000 * unused[sel].sum(),
        "export_sensible_mm": 1000 * excess[sel].sum(),
    }


def one_mode(work, archive, site, mode, case, rows, obs):
    folder = archive / "thermal" / str(site) / (mode + "-" + case) / "zero"
    wat = pd.read_parquet(folder / "out/interchange/H.wat.parquet").set_index(DATES)
    h, t, tr, ref = load(work, site, mode, case)
    i0, zero, bulk = h[:, 4], h[:, 13], h[:, 8]
    assert np.array_equal(h[::24, 0], CODES)
    assert np.array_equal(lag(bulk), i0)
    assert (total(h[:, 2]) - wat.P <= np.finfo("f4").eps * 40 * wat.P).all()
    # Days absent in the bulk dispatch have a detached weather-only trace.
    host = archive / "thermal" / str(site) / (mode + "-" + case) / "zero-audit"
    old = (
        np.memmap(host / "hours.bin", dtype="<f8", mode="r").reshape(-1, 24, 16)
        if (host / "hours.bin").exists()
        else None
    )
    if old is None:
        from weather import ledger

        old = ledger(host, "hours", 16, {})
    bypass = ~CODES.isin(old[:, 0, 0])
    assert np.array_equal(old, h.reshape(-1, 24, 16)[~bypass])
    bypass_p = np.where(bypass, wat.P, 0)
    assert (
        abs(total(h[:, 2]) + bypass_p - wat.P) <= 40 * np.finfo("f4").eps * wat.P
    ).all()
    rain = h[:, 3]
    eps = np.finfo("f8" if mode == "D" else "f4").eps
    assert (
        abs(lag(ref[:, 0]) + t[:, 10] - ref[:, 1] - ref[:, 0])
        <= 8 * eps * (lag(ref[:, 0]) + t[:, 10])
    ).all()
    gate_out = ref[:, 1] + rain

    def daily(swe, delivery, melt, freeze, height, temp, again):
        return pd.DataFrame(
            {
                "s": swe[23::24] * 1000,
                "r": total(delivery) + bypass_p,
                "m": total(melt),
                "f": total(freeze),
                "d": height[23::24],
                "t": np.where(swe[23::24] > 0, temp[23::24], np.nan),
                "return": total(again),
            },
            index=DATES,
        )

    blank = np.zeros_like(bulk)
    missing = np.full_like(bulk, np.nan)
    outputs = {
        "gate": daily(ref[:, 0], gate_out, ref[:, 1], blank, missing, missing, blank),
        "bulk": daily(bulk, zero, h[:, 7], t[:, 6], h[:, 10], t[:, 2], blank),
    }
    for col, f in [("s", "Snow-Water"), ("r", "RM")]:
        assert (
            abs(outputs["bulk"][col] - wat[f])
            <= (np.finfo("f4").eps + 32 * eps) * wat[f]
        ).all()
    for j, name in enumerate(ARMS):
        key = {"site": site, "case": case, "mode": mode, "arm": name}
        a = tr[:, j, :]
        rows["audit"].append(audit(a, h, t, bypass, key))
        if j % 2:
            outputs[name] = daily(
                a[:, 0], a[:, 3], a[:, 4], a[:, 5], a[:, 1], a[:, 2], a[:, 9]
            )
    # The same-start pairs necessarily have identical surface supply.
    assert np.array_equal(tr[:, 0, 4], tr[:, 2, 4])
    assert np.array_equal(tr[:, 0, 8], tr[:, 2, 8])
    clock = pd.DataFrame(
        {
            "p": total(h[:, 2]) + bypass_p,
            "snow": total(t[:, 10]),
            "rain": total(rain) + bypass_p,
            "cloud": t[::24, 11],
            "bypass": bypass,
            "same_drain": total(tr[:, 0, 3]) + bypass_p,
            "same_contact": total(tr[:, 2, 3]) + bypass_p,
            "same_frozen": total(tr[:, 2, 9]),
        },
        index=DATES,
    )
    for name, x in outputs.items():
        key = {"site": site, "case": case, "mode": mode, "arm": name}
        residual = clock.p - x.r - x.s.diff().fillna(x.s)
        rows["balance"].append(
            {
                **key,
                "max_day_mm": abs(residual).max(),
                "date": abs(residual).idxmax().date(),
                "sum_mm": residual.sum(),
                "p_mm": clock.p.sum(),
                "delivered_mm": x.r.sum(),
                "final_mm": x.s.iloc[-1],
            }
        )
        v = x.loc[EVAL]
        o = obs.loc[EVAL]
        score = storage.scores(v.s, o.s)
        mae = abs(v.s - o.s)
        years = []
        for year in np.unique(WY):
            i = WY == year
            model = storage.annual(v.s.values[i])
            observed = storage.annual(o.s.values[i])
            assert model["out"] is not None and observed["out"] is not None
            years.append(
                {
                    **key,
                    "year": year,
                    "mae": mae.values[i].mean(),
                    "peak": model["peak"],
                    "obs_peak": observed["peak"],
                    "peak_bias": model["peak"] - observed["peak"],
                    "peak_lag": model["when"] - observed["when"],
                    "zero_lag": model["out"] - observed["out"],
                }
            )
        rows["annual"].extend(years)
        y = pd.DataFrame(years)
        rows["scores"].append(
            {
                **key,
                **score,
                "depth_mae": abs(v.d - o.d).mean(),
                "peak_bias": y.peak_bias.mean(),
                "peak_lag": y.peak_lag.mean(),
                "zero_lag": y.zero_lag.mean(),
                "zero_mae": y.zero_lag.abs().mean(),
                "melt": v.m.sum() / 43,
                "freeze": v.f.sum() / 43,
                "delivery": v.r.sum() / 43,
            }
        )
    return pd.concat({"obs": obs, "clock": clock, **outputs}, axis=1)


def study(item):
    work, archive, site, case = item
    rows = defaultdict(list)
    obs = (
        observations(site)
        .rename(columns={"obs_swe": "s", "obs_depth": "d"})
        .reindex(DATES)[["s", "d", "obs_p"]]
    )
    d, s = [one_mode(work, archive, site, mode, case, rows, obs) for mode in "DS"]
    for arm in HISTORY:
        for field in ["s", "m", "f", "r"]:
            a = d[arm][field]
            b = s[arm][field]
            diff = abs(a - b)
            day = diff.idxmax()
            rows["paired"].append(
                {
                    "site": site,
                    "case": case,
                    "arm": arm,
                    "field": field,
                    "date": day.date(),
                    "distributed": a[day],
                    "standard": b[day],
                    "maximum": diff.max(),
                    "sum_d": a.sum(),
                    "sum_s": b.sum(),
                }
            )
    if case == MAIN:
        prev = pd.read_parquet(archive / f"{site}-{case}.parquet")
        d["gate_original", "s"] = prev.creep_zero.s
        d["gate_original", "r"] = prev.creep_zero.r
    d.to_parquet(work / f"{site}-{case}.parquet")
    print(site, case, "verified", flush=True)
    return rows


if __name__ == "__main__":
    work, archive = [Path(p).resolve() for p in sys.argv[1:]]
    with ProcessPoolExecutor(5) as pool:
        results = list(
            pool.map(
                study,
                [
                    (work, archive, s, k)
                    for k in [MAIN, *[j for j in KEYS if j != MAIN]]
                    for s in SITES.index
                ],
            )
        )
    for name in results[0]:
        pd.DataFrame(row for job in results for row in job[name]).to_csv(
            HERE / (name + ".csv"), index=False, float_format="%.10g"
        )
