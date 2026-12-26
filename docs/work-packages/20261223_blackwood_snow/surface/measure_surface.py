"""Check independent hourly parcel volumes, energy diagnostic and continuous daily controls."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from build_surface import HERE, LAWS

# isort: split
from measure_load import (
    CODES,
    DATES,
    EVAL,
    KEYS,
    SITES,
    WY,
    logs,
    monthly,
    observations,
    storage,
)


def divide(num, den):
    return np.divide(num, den, out=np.zeros_like(den), where=den > 0)


def audit(log, sim, key, stats, original):
    h = np.memmap(log / "hours.bin", mode="r", dtype="<f8").reshape(-1, 16)
    t = np.memmap(log / "temperature.bin", mode="r", dtype="<f8").reshape(-1, 7)
    assert len(h) == len(t) and np.isfinite(t).all()
    air, start, pre, warm, end, mf, vf = t.T
    _, _, p, r, i0, _, d0, m, i, _, d, _, _, _out, _, _ = h.T
    daily = DATES[CODES.get_indexer(h[::24, 0])]
    eps = np.finfo("f8" if key["mode"] == "D" else "f4").eps
    # Model water must be unchanged, even at hourly precision.
    assert np.array_equal(
        h[:, [0, 1, 2, 3, 4, 5, 7, 8, 9, 13, 14, 15]],
        original[:, [0, 1, 2, 3, 4, 5, 7, 8, 9, 13, 14, 15]],
    )
    assert not i0[0] and not (mf[i == 0].any() or vf[i == 0].any() or end[i == 0].any())
    assert (start[1:] == end[:-1]).all() and (pre <= 0).all() and (end <= 0).all()
    assert ((warm >= 0) & (warm <= 1)).all()
    for v in [mf, vf]:
        assert ((v >= 0) & (v <= 1)).all()
    cooling = divide(2 * 0.24 * 3600 * np.ones_like(i0), 2100000 * i0 * d0)
    check = np.minimum(0.0, air + (start - air) * np.exp(-cooling))
    assert abs(pre - check).max() <= 128 * np.finfo(float).eps * abs(air).max()
    fresh = p - r
    energy = 2100000 * (i * end - (i0 - m) * pre - fresh * np.minimum(0, air))
    assert (
        abs(energy)
        <= 32 * eps * 2100000 * (abs(i * end) + abs(i0 * pre) + p * abs(air))
    ).all()
    # Reconstruct from previous closing fractions, using mass and volume
    # directly and the linear evolution of exp(0.023 rho) for each parcel.
    total = i0 * 1000
    base = total * np.r_[0, mf[:-1]]
    surface = total - base
    lower = d0 * np.r_[0, vf[:-1]]
    upper = d0 - lower

    def parcel(mass, height, load):
        assert ((mass > 0) == (height > 0)).all()
        rho = divide(mass, height)
        increment = 0.023 * 250 * 9.80665 * 3600 / 7622370 * load * np.exp(0.1 * start)
        settled = np.log(np.exp(0.023 * rho) + increment) / 0.023
        return divide(mass, settled)

    b = parcel(base, lower, surface + base / 2)
    u = parcel(surface, upper, surface / 2)
    keep = divide(u, upper)
    if key["law"] == "burial":
        keep *= divide(surface, surface + 1000 * fresh)
    moved = surface * (1 - keep)
    retain = divide(i0 + fresh - m, i0 + fresh)
    height = (b + u + 10 * fresh) * retain
    depth_res = abs(height - d)
    upper_res = abs((u * keep + 10 * fresh) * retain - (1 - vf) * d)
    mass_res = abs((surface * keep + 1000 * fresh) * retain - 1000 * (1 - mf) * i)
    for err, scale in [
        (depth_res, d0 + 10 * p),
        (upper_res, d0 + 10 * p),
        (mass_res, 1000 * (i0 + p)),
    ]:
        assert (err <= 128 * eps * scale).all(), (
            key,
            err.max(),
            divide(err, scale).max() / eps,
        )
    assert (b + u <= d0 * (1 + 32 * eps)).all()
    assert ((mf > 0) == (vf > 0)).all() and ((mf < 1) == (vf < 1)).all()
    for field, values in {
        "top_s": 1000 * i * (1 - mf),
        "top_d": d * (1 - vf),
        "temp": end,
    }.items():
        sim[field] = 0.0
        sim.loc[daily, field] = values[23::24]
    sim["transfer"] = 0.0
    sim.loc[daily, "transfer"] = moved.reshape(-1, 24).sum(1)
    stats.update(
        transfer_mm=moved.sum(),
        max_depth_mm=depth_res.max() * 1000,
        max_surface_mm=upper_res.max() * 1000,
        max_surface_swe_mm=mass_res.max(),
        max_heat_j_m2=abs(energy).max(),
        min_temperature_c=end.min(),
        max_top_density=divide(1000 * i * (1 - mf), d * (1 - vf)).max(),
        max_base_density=divide(1000 * i * mf, d * vf).max(),
        two_hours=((i > 0) & (mf > 0) & (mf < 1)).sum(),
        starts=((i0 == 0) & (i > 0)).sum(),
    )


def one(args):
    work, stations, archive, site, case = args
    rows = {k: [] for k in ["balance", "audit", "pairs", "seasonal", "annual"]}
    obs = (
        observations(site)
        .reindex(DATES)
        .rename(columns={"obs_depth": "d", "obs_swe": "s"})
    )
    source = pd.read_parquet(stations / str(site) / "daily.cli.parquet").precip_mm.sum()
    primary = {}
    for mode in "DS":
        rel = Path(str(site)) / (mode + "-" + case) / "zero"
        data = {}
        with logs(
            work / "creep" / rel, (archive / "creep" / rel).with_name("zero-audit")
        ) as (fast, old):
            original = np.memmap(old / "hours.bin", mode="r", dtype="<f8").reshape(
                -1, 16
            )
            for law in LAWS:
                path = fast if law == "creep" else work / law / rel
                key = {
                    "site": site,
                    "case": case,
                    "mode": mode,
                    "law": law,
                    "arm": "zero",
                }
                sim = storage.load(path, source, key, rows)
                if law != "creep":
                    audit(
                        path.with_name("zero-audit"),
                        sim,
                        key,
                        rows["audit"][-1],
                        original,
                    )
                    for field in ["s", "p", "r", "snow", "melt_mm"]:
                        assert sim[field].equals(data["creep"][field])
                data[law] = sim
                if mode == "D":
                    primary[law] = sim
                ref = primary[law] if mode == "S" else data["creep"]
                if mode == "S" or law != "creep":
                    for field in ["d", "s", "r"] if mode == "S" else ["d"]:
                        change = sim[field] - ref[field]
                        day = abs(change).idxmax()
                        rows["pairs"].append(
                            {
                                **key,
                                "reference": "distributed"
                                if mode == "S"
                                else "one_layer",
                                "field": field,
                                "date": day.date(),
                                "max_abs": abs(change[day]),
                                "value": sim.at[day, field],
                                "reference_value": ref.at[day, field],
                                "total_change": change.sum(),
                            }
                        )
                x = sim.loc[EVAL]
                o = obs.loc[EVAL]
                for year, group in x.groupby(WY):
                    r = o.loc[group.index]
                    err = group.d - r.d
                    rows["annual"].append(
                        {
                            **key,
                            "year": year,
                            "n": err.count(),
                            "abs_m": err.abs().sum(),
                            "sum_m": err.sum(),
                            "swe_abs_mm": abs(group.s - r.s).sum(),
                            "swe_sum_mm": (group.s - r.s).sum(),
                            "swe_n": r.s.count(),
                        }
                    )
        for row in monthly(
            site, case, "zero", obs.loc[EVAL], {k: v.loc[EVAL] for k, v in data.items()}
        ):
            rows["seasonal"].append({**row, "mode": mode})
    primary["obs"] = obs[["s", "d"]]
    combined = pd.concat(primary, axis=1)
    combined.to_parquet(work / f"{site}-{case}.parquet")
    print(site, case, "verified", flush=True)
    return rows


if __name__ == "__main__":
    roots = [Path(s).resolve() for s in sys.argv[1:]]
    with ProcessPoolExecutor(5) as pool:
        result = list(
            pool.map(
                one, [(*roots, site, case) for case in KEYS for site in SITES.index]
            )
        )
    for name in result[0]:
        pd.DataFrame(row for block in result for row in block[name]).to_csv(
            HERE / (name + ".csv"), index=False, float_format="%.10g"
        )
