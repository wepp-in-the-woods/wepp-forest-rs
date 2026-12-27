"""Independent balance of Room observations. Internal arithmetic in m, m³."""

import math
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from observe import SNOW, cases, source

sys.path.insert(0, str(SNOW / "contacts"))
from columns import DATES, f32

U = np.finfo(float).eps / 2


def gamma(n, u=U):
    return n * u / (1 - n * u)


def log_rows(path, code):
    with path.open("rb") as stream:
        for line in stream:
            if line.startswith(code):
                yield line[2:].replace(b"[", b"").replace(b"]", b"")


def budget(result, name, residual, bound):
    gap = np.abs(residual)
    bad = np.flatnonzero(~(gap <= bound))
    if len(bad):
        idx = np.unravel_index(bad[0], gap.shape)
        raise ValueError(
            (
                result["run"],
                name,
                idx,
                residual[idx],
                np.broadcast_to(bound, gap.shape)[idx],
            )
        )
    result[name + "_peak"] = residual.flat[gap.argmax()]
    result[name + "_drift"] = residual.sum()


def daily(home, r, result):
    h, n = r["hill"], int(r["soil_cells"])
    log = home / f"{h}.err"
    folder = home / f"hills/{h}/interchange"
    p = pd.read_parquet(folder / "H.pass.parquet")
    dates = pd.date_range(
        "1980-01-01", "2003-12-31" if r["basin"] == "cedar" else "2025-12-31"
    )
    assert (p.year == dates.year).all() and (p.julian == dates.day_of_year).all()

    def trace(code):
        rows = np.loadtxt(log_rows(log, code), delimiter=",").reshape(len(p), n, -1)
        y, j, i, *fields = np.moveaxis(rows, -1, 0)
        assert (y == p.year.to_numpy()[:, None]).all() and (
            j == p.julian.to_numpy()[:, None]
        ).all()
        assert (i == np.arange(1, n + 1)).all()
        return fields

    (
        a,
        net,
        intake,
        arrivals,
        mobile0,
        held0,
        mobile,
        held,
        transit0,
        transit,
        surface,
        returns,
        incoming,
        lateral,
        deep,
        tile,
        soil_et,
        soil0,
        soil,
        steps,
        cells,
        ep,
        es,
        er,
        omitted,
    ) = trace(b"B,")
    start, rain, canopy, snow, tail, pending, thaw = trace(b"X,")
    assert not tile.any() and (cells.sum(axis=1) == float(r["surface_cells"])).all()
    assert (a == a[0]).all()
    result["days"] = len(p)
    result["max_transit_m3"] = transit.sum(axis=1).max()
    result["max_pending_m3"] = ((pending + tail) * a).sum(axis=1).max()

    def prior(v):
        return np.pad(v[:, :-1], ((0, 0), (1, 0)))

    # Convert once on either side of a face. Never average unequal local depths.
    scale = (
        (intake + abs(soil_et) + deep + soil0 + soil) * a + incoming + lateral + returns
    )
    budget(
        result,
        "soil",
        (soil0 + intake - soil - soil_et - deep) * a + incoming - lateral - returns,
        gamma(24 * 8 + 2 * 10 + 8) * scale,
    )
    budget(
        result,
        "lateral",
        prior(lateral) - incoming,
        gamma(2 * 24 + 3) * (prior(lateral) + incoming),
    )
    wave = gamma((steps + 24) * (cells + 32))
    link_scale = prior(surface) + arrivals + transit0 + transit
    budget(
        result,
        "link",
        prior(surface) + transit0 - arrivals - transit,
        wave * link_scale,
    )
    surface_scale = (
        (abs(net) + intake + mobile0 + held0 + mobile + held) * a
        + arrivals
        + returns
        + surface
    )
    budget(
        result,
        "surface",
        (mobile0 + held0 + net - intake - mobile - held) * a
        + arrivals
        + returns
        - surface,
        wave * surface_scale,
    )
    close = (soil + mobile + held + canopy + snow + tail + pending + thaw) * a + transit
    budget(
        result, "midnight", close[:-1] - start[1:], gamma(12) * (close[:-1] + start[1:])
    )
    # Independent daily reservoir balance after both groundwater releases.
    init, rate, ds, *_ = [
        float(line.split()[0])
        for line in (home / "runs/gwcoeff.txt").read_text().splitlines()
        if line.strip()
    ]
    assert init == ds == 0 and not p.gwdsv.any()
    recharge = (a * deep).sum(axis=1)
    base = np.zeros(len(p))
    storage = np.zeros(len(p) + 1)
    for i, v in enumerate(recharge):
        available = v + storage[i]
        base[i] = rate * available
        storage[i + 1] = available - base[i]
    et = (ep + es + er + omitted) * a
    exports = surface[:, -1] + lateral[:, -1] + base
    residual = (start + rain * a - close - et).sum(axis=1) - exports - np.diff(storage)
    size = (
        (start + abs(rain) * a + close + abs(et)).sum(axis=1)
        + exports
        + storage[:-1]
        + storage[1:]
    )
    budget(
        result,
        "hill",
        residual,
        (wave * (surface_scale + link_scale)).sum(axis=1)
        + gamma(24 * (8 + 12) + 2 * n + 24) * size,
    )
    for name, value, ops in [
        ("runvol", surface[:, -1], 8),
        ("sbrunv", lateral[:, -1], 1),
        ("gwbfv", base, 1),
    ]:
        budget(
            result,
            name,
            value - p[name].to_numpy(),
            gamma(ops, np.finfo(np.float32).eps / 2) * value
            + gamma(len(p) * (n + 4)) * value,
        )
    return {
        (int(y), int(j), k + 1): (
            a[i, k],
            intake[i, k],
            soil0[i, k],
            soil[i, k],
            soil_et[i, k],
            deep[i, k],
            returns[i, k],
            lateral[i, k],
        )
        for i, (y, j) in enumerate(zip(p.year, p.julian))
        if (y, j) in DATES[r["basin"]]
        for k in range(n)
    }


def event(path, r, day, result):
    # Use original trace bytes. K observes intake separately from upstream credit.
    steps, roots, wp = {}, {}, {}
    with path.open("rb") as stream:
        for line in stream:
            if line.startswith(b"CELL,"):
                _, plane, cell, dz, _, _, _, theta, *_ = line.split(b",")
                amount = float(f32(float(dz))) * float(f32(float(theta)))
                wp[int(plane) + 1] = wp.get(int(plane) + 1, 0.0) + amount * (
                    2 if int(cell) == 0 else 1
                )
            if line[:2] not in (
                b"W,",
                b"K,",
                b"P,",
                b"G,",
                b"F,",
            ) and not line.startswith(b"ROOT,"):
                continue
            code, y, j, i, rest = line.split(b",", 4)
            key = int(y), int(j), int(i)
            if key not in day:
                continue
            if code == b"ROOT":
                roots[key] = np.fromstring(rest, sep=",")
            else:
                hour, values = rest.split(b",", 1)
                bucket = steps.setdefault((*key, int(hour)), {})
                assert code not in bucket
                bucket[code] = np.fromstring(values, sep=",")
    assert len(roots) == len(day) and len(steps) == len(day) * 24
    errors = {k: [] for k in ("layer", "column", "credit", "root", "event", "hour")}

    def check(k, v, scale, ops):
        gap = np.atleast_1d(v)
        if not (abs(gap) <= gamma(ops) * scale).all():
            raise ValueError((r["run"], key, t, k, gap, scale))
        errors[k].extend(gap)

    n = int(r["soil_cells"])
    hours = {}
    for key in sorted(day):
        y, j, i = key
        a, entry, opening, closing, loss, basal, overflow, terminal = day[key]
        totals = np.zeros(5)
        last = None
        for t in range(24):
            s = steps[*key, t]
            w, k, p, g, f = (s[c] for c in (b"W", b"K", b"P", b"G", b"F"))
            raw, ice, fc, _, cap = w[3:].reshape(-1, 5).T
            pre, dz, kv, _, hk, _ = k[1:].reshape(-1, 6).T
            close, draw = f[2:].reshape(-1, 2).T
            cap, fc, kv, hk = map(f32, (cap, fc, kv, hk))
            assert a == w[0] and min(raw.min(), close.min(), draw.min()) >= 0
            if last is None:
                check(
                    "column",
                    (raw + ice).sum() + wp[i] - opening,
                    opening,
                    len(raw) * 2 + 2,
                )
            else:
                assert np.array_equal(raw, last)
            last = close
            credit = np.zeros_like(raw)
            if i > 1:
                prev = steps[y, j, i - 1, t]
                for z, v in enumerate(prev[b"F"][3::2]):
                    credit[min(z, len(raw) - 1)] += prev[b"W"][0] * v
            check(
                "credit",
                (pre - raw) * a - credit,
                (raw + pre) * a + credit,
                3 * len(raw) + 6,
            )
            supply = credit / a
            assert dz[0] == dz[1]
            supply[:2] += k[0] / 2
            # Compute downward and upward movements without differencing the closes.
            wet = raw + supply
            down = np.zeros_like(raw)
            for z in reversed(range(len(raw))):
                avail = max(0.0, wet[z] - max(0.0, fc[z] - ice[z]))
                if z == len(raw) - 1:
                    potential = min(3600 * kv[z], avail / 24)
                else:
                    rel = (wet[z] + ice[z]) / cap[z]
                    full = rel >= 0.95 or wet[z + 1] + ice[z + 1] >= 0.95 * cap[z + 1]
                    factor = 1 if full else max(0.002, rel ** hk[z])
                    potential = min(
                        3600 * kv[z] * factor,
                        max(0.0, cap[z + 1] - ice[z + 1] - wet[z + 1]),
                    )
                down[z] = min(potential, avail - draw[z])
                wet[z] -= draw[z] + down[z]
                if z + 1 < len(raw):
                    wet[z + 1] += down[z]
            debit = p[1:] - g[2:]
            assert not debit[1:].any() and (t == 23 or not debit.any())
            scale = (raw + ice + abs(supply) + cap).sum()
            ops = (len(raw) + 1) * 32
            check("layer", wet - p[1:], scale, ops)
            wet -= debit
            for z in reversed(range(1, len(raw))):
                excess = max(0.0, wet[z] - max(0.0, cap[z] - ice[z]))
                wet[z] -= excess
                wet[z - 1] += excess
            wet[0] -= f[1]
            check("layer", wet - close, scale, ops)
            check("column", down[-1] - p[0], scale, ops)
            check("column", draw.sum() - f[0], scale, ops)
            balance = (raw + supply - close - debit).sum() - f[0] - f[1] - p[0]
            check("column", balance, scale, ops)
            totals += [k[0], debit.sum(), p[0], f[1], f[0] * a]
            hour = hours.setdefault((y, j, t), np.zeros(6))
            hour += [
                a * raw.sum(),
                a * k[0],
                a * close.sum(),
                a * debit.sum(),
                a * (p[0] + f[1]),
                a * f[0] if i == n else 0.0,
            ]
        root = roots[key]
        before, after, frozen = root[9:].reshape(-1, 7).T[1:4]
        assert np.array_equal(last, before) and np.array_equal(ice, frozen)
        uptake = (before - after).sum()
        check("root", uptake - (root[6] - root[5] + root[7]), scale, ops)
        check("event", (after + ice).sum() + wp[i] - closing, scale, ops)
        totals[1] += uptake
        totals[-1] /= a
        check(
            "event",
            totals - [entry, loss, basal, overflow / a, terminal / a],
            scale,
            ops * 24,
        )
    for start, supply, close, sink, leak, side in hours.values():
        check(
            "hour",
            start + supply - close - sink - leak - side,
            start + supply + close,
            (n + 1) * 32,
        )
    for label, values in errors.items():
        result[label + "_peak"] = max(values, key=abs)
        result[label + "_drift"] = math.fsum(values)
    result.update(
        hours=len(hours),
        columns=len(steps),
        layers=sum(len(s[b"P"]) - 1 for s in steps.values()),
    )


def one(task):
    work, r = task
    home = work / ("trace" + r["target"]) / r["run"]
    result = {"run": r["run"]}
    day = daily(home, r, result)
    event(source(r) / (r["hill"] + ".err"), r, day, result)
    print(result["run"], flush=True)
    return result


if __name__ == "__main__":
    work = Path(sys.argv[1])
    jobs = [
        (work, r)
        for r in cases()
        if r["mode"] == "D" and (len(sys.argv) == 2 or r["run"] in sys.argv[2:])
    ]
    with ProcessPoolExecutor(6) as pool:
        table = pd.DataFrame(pool.map(one, jobs))
    if len(sys.argv) == 2:
        assert table.hours.sum() == 1056
        table.to_csv(work / "ledger.csv", index=False, float_format="%.12g")
