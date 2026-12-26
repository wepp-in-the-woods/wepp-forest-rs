"""Audit the hourly trace and project it onto common dry spells and wet dates."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from replay import CODES, DATES, FIELDS, KEYS, SITES, observations, stream, water

BLOCKS = {0: "continuous", 1: "swe", 5: "age", 2: "density", 3: "limit"}
ENERGY = ["solar", "air", "wind_dew", "rain_heat"]


def validate(f, mode):
    # Bounds from the number of serial operations in the depth/density
    # update and unit conversions, scaled to incoming + stored water.
    eps = np.finfo("f8" if mode == "D" else "f4").eps / 2
    gamma = 48 * eps / (1 - 48 * eps)
    s, p = f.d0 * f.rho0, f.p
    mass = s + p - f.depth * f.rho - f.rm
    route = f.rain - f.held + f.drainage - f.rm
    for error in (mass, route):
        assert (abs(error) <= gamma * (s + p)).all(), error.abs().max()
    assert (f.held >= 0).all() and (f.held <= f.rain).all()
    # Independent snow release calculation on dry hours. Calculate the
    # excess from closing depth directly, with no update to density.
    excess = s - 350 * f.depth
    predicted = np.where(f.rho0 >= 350, f["melt"], np.maximum(0, excess))
    dry = (p == 0) & (f.avg >= 0)
    diff = abs(predicted[dry] - f.drainage[dry])
    assert (diff <= gamma * s[dry]).all(), diff.max()
    return {
        "hours": len(f),
        "max_balance_mm": abs(mass).max(),
        "max_route_mm": abs(route).max(),
        "max_dry_mm": diff.max(),
    }


def potential(f, dew):
    # MELT terms independently evaluated in double precision. Solar ratio
    # is one for the S12 albedo. The signed terms are in mm equivalent.
    temp = 1.8 * f.temp
    td = 1.8 * dew
    wind = f.wind * 3600 / 1609
    solar = 0.0607 * f.rad * (1 - f.cover)
    air = (0.025 * temp - 0.84 * (1 - f.cloud) * (1 - f.cover)) / 24
    exchange = np.where(
        wind > 0,
        0.0084
        / 24
        * wind
        * (1 - 0.8 * f.cover)
        * (0.22 * temp + 0.78 * td)
        * 1.57
        * 10 ** (-1 / 6)
        + 0.8 * f.cover * 0.045 / 24 * temp,
        0.045 / 24 * temp,
    )
    rain = 0.007 * f.rain * 0.03937 * np.where(td > 0, td, temp)
    return 25.4 * (solar + air + exchange + rain)


def daily(path, mode):
    raw = stream(path)
    f = pd.DataFrame(raw.reshape(-1, len(FIELDS)), columns=FIELDS)
    assert (f.hour.to_numpy().reshape(-1, 24) == np.arange(1, 25)).all()
    assert np.isfinite(raw).all()
    ledger = validate(f, mode)
    active = (f.d0 > 0) & (f.avg >= 0)
    native = (f.a + f.b + f.c + f.d) * 25.4
    signed = potential(f, f.dew)
    error = abs(native - signed.where(active, 0))
    ledger["max_potential_diff_mm"] = error.max()
    assert (
        error
        <= 64
        * np.finfo("f4").eps
        * (1 + abs(signed) + 25.4 * (abs(f.a) + abs(f.b) + abs(f.c) + abs(f.d)))
    ).all()

    def day_sum(x):
        return np.asarray(x).reshape(-1, 24).sum(axis=1)

    start = f.iloc[::24].reset_index(drop=True)
    ix = CODES.get_indexer(start.date.astype(int))
    assert (ix >= 0).all()
    end = f.iloc[23::24].reset_index(drop=True)
    t = pd.DataFrame(
        dict(
            date=DATES[ix],
            tag=start.id.astype(int),
            d0=start.d0,
            rho0=start.rho0,
            age0=start.age0,
            s0=start.d0 * start.rho0,
            depth=end.depth,
            rho=end.rho,
            s=end.depth * end.rho,
            avg=start.avg,
            cover=start.cover,
            p=day_sum(f.p),
            rain=day_sum(f.rain),
            snow=day_sum(f.p - f.rain),
            melt=day_sum(f["melt"]),
            drain=day_sum(f.drainage),
            held=day_sum(f.held),
            rm=day_sum(f.rm),
            potential=day_sum(native.clip(lower=0)),
            h4_potential=day_sum(potential(f, f.h4).clip(lower=0).where(active, 0)),
            blocked=day_sum(signed.clip(lower=0).where((f.avg < 0) & (f.d0 > 0), 0)),
            reset=day_sum(f.rain < f.p),
            thaw_hours=day_sum((f.temp > 0) & (f.d0 > 0)),
            **{name: day_sum(f[col] * 25.4) for name, col in zip(ENERGY, "abcd")},
        )
    )
    primary = t[t.tag == 0].set_index("date")
    logged = water(path / "out").loc[primary.index]
    for col, wat in zip(["p", "rm", "s"], ["P", "RM", "Snow-Water"]):
        ledger["max_wat_" + col + "_mm"] = (primary[col] - logged[wat]).abs().max()
    # Compare hourly arrivals, air, radiation and initial pack exactly.
    wet = raw[raw[:, 0, 1] == 4]
    controls = wet[:, :, [6, 7, 8, 9, 10, 11, 12, 13, 14]]
    return t, ledger, controls


def site_mode(job):
    root, site, mode = job
    root = root / str(site)
    obs = observations(site).reindex(DATES)
    starts = pd.read_csv(
        root / (mode + "-rst-daily") / "starts.txt", sep=" ", header=None
    )
    days = DATES[CODES.get_indexer(starts[0])]
    kind = pd.Series(starts[1].to_numpy(), index=days)
    dry = kind[kind < 4]
    wet = kind[kind == 4]
    spells = dry.index.to_series().where(dry == 1).ffill()
    records = []
    ledger = []
    anchors = {}
    storms = []
    brackets = []
    for case in KEYS:
        t, a, controls = daily(root / (mode + "-" + case), mode)
        meta = {"site": site, "mode": mode, "case": case}
        ledger.append(dict(**meta, **a))
        lookup = {tag: u.set_index("date") for tag, u in t.groupby("tag")}
        for tag, name in BLOCKS.items():
            x = lookup[tag].loc[dry.index].copy()
            assert x.p.eq(0).all()
            x["obs"] = obs.obs_swe
            x["obs0"] = obs.obs_swe.shift()
            x["obs_depth"] = obs.obs_depth
            x["obs_d0"] = obs.obs_depth.shift()
            x["verified"] = (
                obs.WTEQ.str.startswith("V/")
                & obs.WTEQ.shift().str.startswith("V/")
                & obs.PREC.str.startswith("V/")
                & obs.PREC.shift().str.startswith("V/")
            )
            x["spell"] = spells
            x["loss"] = x.obs0 - x.obs
            if tag in (2, 3):
                # The phase rule cannot affect an identical dry restart.
                key = (case.split("-")[1], tag)
                if case.startswith("rst"):
                    anchors[key] = x
                else:
                    pd.testing.assert_frame_equal(anchors[key], x, check_exact=True)
            records.append(x.assign(**meta, trial=name).reset_index(names="day"))
        for tag in (0, 4):
            x = lookup[tag].loc[wet.index].copy()
            storms.append(
                x.assign(**meta, trial="wet" if tag else "history").reset_index(
                    names="day"
                )
            )
        if case == KEYS[0]:
            assert (
                lookup[0]
                .loc[wet.index]
                .drop(columns="tag")
                .equals(lookup[4].drop(columns="tag"))
            )
            brackets.append(t[t.tag >= 6].assign(**meta))
            common = controls[:, :, -1]
            opening = lookup[4][["d0", "rho0", "age0"]]
        np.testing.assert_array_equal(controls[:, :, -1], common)
        assert opening.equals(lookup[4][["d0", "rho0", "age0"]])
        if case.startswith("rst"):
            anchors[case.split("-")[1]] = controls
        else:
            np.testing.assert_array_equal(anchors[case.split("-")[1]], controls)
    if site == 848:
        checks = pd.concat(brackets).set_index("tag")
        assert checks.loc[6, "rm"] < checks.loc[7, "rm"]
        assert checks.loc[7, "rm"] > 0 and checks.loc[8, "rm"] > 0
        assert checks.loc[9, "rm"] == 0 < checks.loc[10, "rm"] == checks.loc[11, "rm"]
        assert checks.loc[12, "rho"] > 249 and checks.loc[13, "rho"] > 250
        assert checks.loc[14, "rho"] == 251
    return (
        pd.concat(records),
        pd.concat(storms),
        pd.DataFrame(ledger),
        pd.concat(brackets),
    )


if __name__ == "__main__":
    work = Path(sys.argv[1])
    jobs = [(work, site, m) for site in SITES.index for m in "DS"]
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(site_mode, jobs))
    for name, parts in zip(["dry", "wet", "audit", "brackets"], zip(*results)):
        t = pd.concat(parts, ignore_index=True)
        print(name, t.shape)
        t.to_parquet(work / (name + ".parquet"), index=False)
