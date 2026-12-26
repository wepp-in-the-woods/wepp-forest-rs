"""Separate fresh volume from settling using archived immediate-drainage hours."""

import hashlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "load"))

# isort: split
from measure_load import CODES, DATES, EVAL, KEYS, SITES, observations

MAIN = "hp-daily"
GRAVITY = 9.80665  # m/s²
FRESH = 100.0  # kg/m³, S12
HOURS = np.arange(24)


def settled(rho, load, temp):
    """One hour, liquid-free Crocus viscosity. Load in kg/m² above the midpoint."""
    gain = 0.023 * 250 * GRAVITY * load * 3600 / 7622370
    return rho + np.log1p(gain * np.exp(0.1 * temp - 0.023 * rho)) / 0.023


def ledger(folder, name, cols, stats):
    path = folder / (name + ".bin")
    data = (
        path.read_bytes()
        if path.is_file()
        else subprocess.check_output(["zstd", "-dc", str(path) + ".zst"])
    )
    stats[name + "_sha256"] = hashlib.sha256(data).hexdigest()
    array = np.frombuffer(data, dtype="<f8").reshape(-1, 24, cols)
    assert np.isfinite(array).all()
    return array


def archive(work, site, case, mode):
    stats = {"site": site, "case": case, "mode": mode}
    root = work / "creep" / str(site) / f"{mode}-{case}" / "zero-audit"
    h = ledger(root, "hours", 16, stats)
    t = ledger(root, "temperature", 5, stats)
    idx = CODES.get_indexer(h[:, 0, 0])
    assert len(t) == len(h) and min(idx) >= 0 and np.all(np.diff(idx) > 0)
    assert (h[:, :, 0] == h[:, 0:1, 0]).all() and (h[:, :, 1] == HOURS + 1).all()
    _, _, p, r, i0, l0, d0, m, i, l, d, _, _, out, _, _ = h.transpose(2, 0, 1)
    assert not (l0.any() or l.any()) and (i >= 0).all() and (r <= p).all()
    for left, right in [(i0, i), (d0, d), (t[:, :, 1], t[:, :, 4])]:
        assert (left.ravel()[1:] == right.ravel()[:-1]).all()
        assert not right[np.where(np.diff(idx) > 1)[0], -1].any()
    fresh = p - r
    eps = np.finfo("f8" if mode == "D" else "f4").eps
    mass_error = i0 + p - i - out
    assert (abs(mass_error) <= 32 * eps * (i0 + p)).all()
    density = np.divide(1000 * i0, d0, out=np.zeros_like(d0), where=i0 > 0)
    rho = settled(density, 500 * i0, t[:, :, 1])
    short = d0 - np.divide(1000 * i0, rho, out=np.zeros_like(d0), where=i0 > 0)
    add = 1000 * fresh / FRESH
    melt = (d0 - short + add) * np.divide(
        m, i0 + fresh, out=np.zeros_like(i0), where=i0 + fresh > 0
    )
    residual = d0 + add - short - melt - d
    assert (abs(residual) <= 64 * eps * (d0 + 1000 * p / FRESH)).all()
    stats.update(
        hours=i.size,
        water_error_mm=1000 * abs(mass_error).max(),
        depth_error_mm=1000 * abs(residual).max(),
    )
    df = pd.DataFrame(
        {
            "pos": np.arange(len(idx)),
            "p": 1000 * p.sum(1),
            "snow": 1000 * fresh.sum(1),
            "melt": 1000 * m.sum(1),
            "raw0": d0[:, 0],
            "raw1": d[:, -1],
            "raw_s0": 1000 * i0[:, 0],
            "raw_s1": 1000 * i[:, -1],
            "add": add.sum(1),
            "settle": short.sum(1),
            "loss": melt.sum(1),
            "continuous": (i0[:, 0] > 0) & (i > 0).all(1),
            "temp": t[:, :, 1].mean(1),
        },
        index=DATES[idx],
    ).reindex(EVAL)
    if mode == "D":
        ref = pd.read_parquet(work / f"{site}-{case}.parquet")["zero_creep"]
        for k, field in [("raw_s1", "s"), ("raw1", "d")]:
            np.testing.assert_allclose(
                df[k].fillna(0),
                ref[field],
                rtol=2 * np.finfo("f4").eps,
                atol=0.5e-9 if field == "d" else 0,
            )
    df = df[df.continuous.eq(True)].copy()
    stats["continuous"] = len(df)
    return stats, df, t[:, :, 1], fresh


def observed(site):
    o = observations(site).reindex(DATES)
    o["d0"] = o.obs_depth.shift()
    v = o.SNWD.str.startswith("V/").fillna(False)
    o["verified"] = o.strict & v & v.shift(fill_value=False)
    return o.rename(
        columns={
            "obs_open": "s0",
            "obs_swe": "s1",
            "obs_depth": "d1",
            "obs_change": "ds",
            "obs_p": "gauge",
            "obs_high": "high",
        }
    )


def match(frame, o, shift=0):
    # Shift the entire station interval as a unit, including both opening stocks.
    z = frame.join(
        o.shift(-shift)[["s0", "s1", "d0", "d1", "ds", "gauge", "high", "verified"]]
    )
    z = z[(z[["s0", "s1", "d0", "d1"]] > 0).all(axis=1) & (z.gauge >= 0)].copy()
    z["dry"] = (z.gauge == 0) & (z.p == 0)
    z["gain"] = (z.gauge > 0) & (z.ds > 0) & (z.snow > 0)
    z["cold"] = z.gain & (z.high <= 0)
    z["year"] = z.index.year + (z.index.month >= 10)
    z["month"] = z.index.month
    z["change"] = z.d1 - z.d0
    z["raw"] = z.raw1 - z.raw0
    z["fixed"] = (
        z.d0 * z.s1 / z.s0 - z.d0
    )  # mass change alone, constant opening density
    return z


def step(mass, depth, delta, temp, weights, *, mix, parcels=None, surface_first=False):
    """Vectorized 24-hour trial. Each row starts with the supplied mass and depth."""
    rho = mass / depth
    old = warm = neutral = rho
    fresh = np.zeros_like(mass)
    top = np.full_like(mass, FRESH)
    if parcels is not None:
        old, top, fresh = parcels
    for hour in HOURS:
        inc = delta * weights[:, hour]
        fact = temp[:, hour]
        stress = mass / 2
        bottom = mass - fresh
        # Separate old and incoming snow for just this trial. Integrated
        # overburden stress equals that of the one-layer column.
        old = settled(old, bottom / 2 + fresh, fact)
        top = settled(top, fresh / 2, fact)
        rho = settled(rho, stress, fact)
        warm = settled(warm, stress, 0.0)
        neutral = settled(neutral, stress, fact)
        add = np.where(mix, inc, 0.0)
        top = np.divide(
            fresh + add,
            fresh / top + add / FRESH,
            out=np.full_like(mass, FRESH),
            where=(fresh + add) > 0,
        )
        # No phase identification on dry days. Share the measured mass
        # change between parcels in proportion to opening mass.
        remaining = fresh * ((mass + inc) / mass)
        if surface_first:
            remaining = np.where(inc < 0, np.maximum(fresh + inc, 0.0), remaining)
        fresh = np.where(mix, fresh + add, remaining)
        rho = (mass + add) / (mass / rho + add / FRESH)
        warm = (mass + add) / (mass / warm + add / FRESH)
        mass = mass + inc
    layer = (mass - fresh) / old + fresh / top
    return {
        "one": mass / rho,
        "split": layer,
        "warm": mass / warm,
        "neutral": mass / neutral,
    }, (old, top, fresh)


def trials(z, temperature, snow, sensitivity=False):
    take = z.pos.to_numpy(int)
    t = temperature[take]
    f = snow[take]
    gain = z.gain.to_numpy()
    fsum = f.sum(1, keepdims=True)
    # A dry interval has no new volume from snowfall. Spread net change
    # uniformly, scaling depth at fixed density after each compaction step.
    w = np.divide(f, fsum, out=np.full_like(f, 1 / 24), where=fsum > 0)
    np.testing.assert_allclose(w.sum(1), 1.0)
    s0, d0, ds = z[["s0", "d0", "ds"]].to_numpy().T
    for key, d in step(s0, d0, ds, t, w, mix=gain)[0].items():
        z[key] = d - d0
    if sensitivity:
        for name, weights in [
            ("early", HOURS == 0),
            ("late", HOURS == 23),
            ("even", np.ones(24) / 24),
        ]:
            z[name] = (
                step(s0, d0, ds, t, np.broadcast_to(weights, t.shape), mix=gain)[0][
                    "one"
                ]
                - d0
            )
    z["err"] = z.one - z.change
    z["split_err"] = z.split - z.change
    z["mae"] = abs(z.err)
    z["split_mae"] = abs(z.split_err)
    return t, w


def spells(z, t, w):
    # Restart at each break in class, calendar or water year. Retain density
    # through each spell, using a single mixed pack across midnight.
    starts = (
        (z.dry != z.dry.shift())
        | (z.index.to_series().diff() != pd.Timedelta(days=1))
        | (z.year != z.year.shift())
    )
    z["spell"] = starts.cumsum()
    group = z.groupby("spell")
    z["day"] = group.cumcount() + 1
    z["length"] = group.dry.transform("size")
    depth = np.empty(len(z))
    s0, d0, ds = z[["s0", "d0", "ds"]].to_numpy().T
    gain = z.gain.to_numpy()
    for day, rows in z.groupby("day").indices.items():
        d = d0[rows] if day == 1 else depth[rows - 1]
        depth[rows] = step(s0[rows], d, ds[rows], t[rows], w[rows], mix=gain[rows])[0][
            "one"
        ]
    z["carried"] = depth
    z["drift"] = depth - z.d1


def follow(z, t, w):
    """Carry the fresh parcel from a gain spell through the immediately following dry spell."""
    # Keep the first and last day of each complete observed pair of spells.
    linked = (
        z.dry
        & z.gain.shift()
        & z.index.to_series().diff().eq(pd.Timedelta(days=1))
        & z.year.eq(z.year.shift())
    )
    pairs = z.spell[linked].to_numpy()
    take = z.spell.isin(np.r_[pairs - 1, pairs]).to_numpy()
    ix = np.flatnonzero(take)
    seq = z.iloc[ix].copy()
    seq["event"] = seq.spell - seq.dry.astype(int)
    seq["elapsed"] = seq.groupby("event").cumcount() + 1
    s0, d0, ds = seq[["s0", "d0", "ds"]].to_numpy().T
    gain = seq.gain.to_numpy()

    def carry(weights, surface_first=False):
        history = np.empty((len(seq), 5))
        for day, k in seq.groupby("elapsed").indices.items():
            if day == 1:
                d = d0[k]
                state = None
            else:
                d = history[k - 1, 0]
                state = history[k - 1, 2:].T
            result, state = step(
                s0[k],
                d,
                ds[k],
                t[ix[k]],
                weights[k],
                mix=gain[k],
                parcels=state,
                surface_first=surface_first,
            )
            history[k] = np.column_stack([result["one"], result["split"], *state])
        return history[:, :2]

    timing = w[ix]
    z.loc[seq.index, "event"] = seq.event
    z.loc[seq.index, ["bulk", "layer"]] = carry(timing)
    z.loc[seq.index, "surface"] = carry(timing, True)[:, 1]
    for label, clock in [
        ("early", HOURS == 0),
        ("even", np.ones(24) / 24),
        ("late", HOURS == 23),
    ]:
        weights = np.where(gain[:, None], clock, timing)
        z.loc[seq.index, [label + "_bulk", label + "_layer"]] = carry(weights)
    np.testing.assert_allclose(
        z.loc[z.gain & z.event.notna(), "bulk"],
        z.loc[z.gain & z.event.notna(), "carried"],
    )


def run(work, site, case, mode):
    stats, frame, t, f = archive(work, site, case, mode)
    primary = case == MAIN and mode == "D"
    o = observed(site)
    rows = []
    for shift in [0, -1, 1] if primary else [0]:
        paired = match(frame, o, shift)
        z = paired[paired.dry | paired.gain].copy()
        if not shift:
            stats.update(
                paired=len(paired),
                dry=z.dry.sum(),
                gain=z.gain.sum(),
                other=len(paired) - len(z),
                cold=z.cold.sum(),
            )
        sel = primary and not shift
        temps, w = trials(z, t, f, sel)
        if case == MAIN and not shift:
            spells(z, temps, w)
            follow(z, temps, w)
        z["site"], z["mode"], z["case"], z["shift_days"] = site, mode, case, shift
        rows.append(z)
    return stats, pd.concat(rows)


if __name__ == "__main__":
    from concurrent.futures import ProcessPoolExecutor

    work, out = map(Path, sys.argv[1:])
    out.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        jobs = [
            pool.submit(run, work, site, case, mode)
            for site in SITES.index
            for case in KEYS
            for mode in "DS"
        ]
        stats, blocks = zip(*(job.result() for job in jobs))
    pd.DataFrame(stats).to_csv(HERE / "archive.csv", index=False, float_format="%.10g")
    pd.concat(blocks).rename_axis("date").reset_index().to_parquet(
        out / "pairs.parquet", index=False
    )
