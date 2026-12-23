"""S4 history checks. Read the mineral ledger independently of the station sums."""

import sys
from collections import defaultdict
from datetime import date
from math import fsum
from pathlib import Path

import numpy as np
from phase import CLEAN, phase
from trial import S3, base

# isort: split
import report as s3
from audit import GOAL
from compare import FOCUS, calendar, check, gamma, period, write

U = 2**-53
RULES = ["outlet", "span"]
ZERO = np.zeros(5)


def records(log, pilot=False):
    active = True
    with log.open() as stream:
        for line in stream:
            if line.startswith("SHIFT "):
                active = False
            if line.startswith("DONE"):
                active = True
            if not active:
                continue
            if line.startswith("SUPPLY span "):
                f = line.translate(CLEAN).split()
                idx = tuple(map(int, f[2:6]))
                info = np.array(f[6:], float)
                tags = defaultdict(dict)
                endpoint = None
            elif line.startswith("TAG "):
                _, kind, k, d, *values = line.translate(CLEAN).split()
                key = int(k), int(d)
                assert key not in tags[kind]
                tags[kind][key] = np.array(values, float)
            elif line.startswith("STOCK "):
                endpoint = np.array(line.translate(CLEAN).split()[1:], float)
            elif line.startswith("MASS span "):
                f = line.translate(CLEAN).split()
                assert idx == tuple(map(int, f[2:6]))
                assert (endpoint is None) == pilot
                yield idx, np.array(f[6:], float), info, tags, endpoint


def supply(v, info):
    # Independent physical mass from ENRICH region endpoints. Use the
    # direct station sum for a fully absorbed load (no wet ENRICH call).
    early, last, scale, theta, ld = info[:5]
    frac, fidel = info[7:12], info[12:17]
    r = info[17:].reshape(-1, 9)
    if early + last == 0:
        assert ld == theta == 0 and not v[8:13].any()
        return frac * v[0], v[1]
    previous = 0.0
    up = fsum(v[3:8]) / scale
    rill = bed = 0.0
    mix = v[3:8].copy()
    for x, y, top, bottom, *ratios in r:
        added = max(0.0, top - up - theta * (x - previous)) * scale
        rill += added
        bed += ((top - bottom) + theta * (y - x)) * scale
        available = mix + frac * added + fidel * theta * (y - previous) * scale
        up = bottom
        mix = np.array(ratios) * up * scale
        assert max(mix - available) <= gamma(440 + 40 * len(r), U) * sum(v)
        previous = y
    rill += max(0.0, ld - up - theta * (1 - previous)) * scale
    return frac * rill + fidel * theta * scale, bed


def ledger(root, pilot, i, n, m, start, tables):
    stock = np.zeros((m, 5))
    daily = np.zeros((n, 4, 5))
    source_bound = defaultdict(float)
    sources = defaultdict(lambda: np.zeros((3, 5)))
    pending = defaultdict(dict)
    rows = 0
    maxlocal = maxlink = maxbed = max_scalar = 0.0
    ops = np.zeros(n, int)
    new = records(root / str(i) / "log")
    old = records(pilot / str(i) / "log", True)
    for (idx, v, info, tags, committed), (prev, w, raw, _, _) in zip(
        new, old, strict=True
    ):
        assert idx == prev and np.array_equal(info[:4], raw[:4])
        assert np.isfinite(info).all()
        d, k, dt, minute = idx
        j = d - 1
        t = j * 1440 + minute
        inc, out = v[3:8], v[8:13]
        gen, bed = supply(v, info)
        # Bound by the arithmetic on all five classes at the source
        # of the current transfer, including the earlier OFEs.
        count = (440 + 40 * ((len(info) - 17) // 9)) * m
        ops[j] += count
        bound = gamma(count, U) * (sum(v) + gen.sum() + bed)
        change = abs(fsum(v[8:13]) - fsum(w[8:13]))
        max_scalar = max(max_scalar, change)
        assert change <= bound
        # Test each original result against its own physical inputs.
        previous_gen, _ = supply(w, raw) if not np.array_equal(v, w) else (gen, bed)
        if max(w[8:13] - w[3:8] - previous_gen) > bound:
            assert len(info) == 17 and info[4] <= 1e-5 and v[1] == 0
            assert np.array_equal(raw, info) and np.array_equal(v[:8], w[:8])
            for c, (before, after, supplied) in enumerate(
                zip(w[8:13], out, w[3:8] + previous_gen, strict=True)
            ):
                tables["blend"].append(
                    {
                        "id": i,
                        "date": calendar(start, j),
                        "ofe": k,
                        "minute": minute,
                        "ldtop": info[4],
                        "particle": c + 1,
                        "available_kg": supplied,
                        "legacy_kg": before,
                        "positive_kg": after,
                        "excess_kg": before - supplied,
                    }
                )
        arrived = pending.pop((k, t), {})
        assert arrived.keys() == tags["IN"].keys(), (i, idx, arrived, tags)
        for key, x in arrived.items():
            error = abs(x - tags["IN"][key])
            assert (error <= gamma(12, U) * (x + tags["IN"][key])).all()
            maxlink = max(maxlink, max(error))
        for kind in ["IN", "BED", "OUT"]:
            for key, x in tags[kind].items():
                assert (x >= 0).all() and key[0] <= k and key[1] <= d
        sinks = sum(tags["BED"].values(), ZERO)
        tagged = sum(tags["OUT"].values(), ZERO)
        error = max(
            max(abs(tagged - out)),
            max(abs(sum(tags["IN"].values(), ZERO) - inc)),
            max(abs(inc + gen - out - sinks)),
            abs(sinks.sum() - bed),
        )
        assert error <= bound, (i, idx, error, bound, v, gen, bed, sinks)
        maxlocal = max(maxlocal, error)
        delta = committed - stock[k - 1]
        assert (delta >= 0).all()
        assert (abs(delta - sinks) <= gamma(3, U) * (committed + sinks)).all()
        maxbed = max(maxbed, max(abs(delta - sinks)))
        stock[k - 1] = committed
        daily[j, 0] += gen
        daily[j, 1] += sinks
        daily[j, 2] += delta
        if k == m:
            daily[j, 3] += out
        keys = set(tags["IN"]) | set(tags["BED"]) | set(tags["OUT"]) | {(k, d)}
        for key in keys:
            generated = gen if key == (k, d) else ZERO
            stored = tags["BED"].get(key, ZERO)
            exported = tags["OUT"].get(key, ZERO)
            residual = tags["IN"].get(key, ZERO) + generated - stored - exported
            assert max(abs(residual)) <= bound, (i, idx, key, residual, bound)
            source_bound[key] += bound
            s = sources[key]
            s[0] += generated
            s[1] += stored
            if k == m:
                s[2] += exported
        if k < m and tags["OUT"]:
            early, last = info[:2]
            for at, vol in [(t, early), (t + dt, last)]:
                if vol > 0:
                    dest = pending[k + 1, at]
                    for key, x in tags["OUT"].items():
                        dest[key] = dest.get(key, ZERO) + x * (vol / (early + last))
        rows += 1
    assert not pending
    maxsource = 0.0
    for (k, d), (gen, dep, out) in sources.items():
        err = abs(gen - dep - out)
        maxsource = max(maxsource, max(err))
        assert max(err) <= source_bound[k, d], (i, k, d, err)
    for k in range(1, m + 1):
        vals = np.array([v for (o, d), v in sources.items() if o == k]).reshape(
            -1, 3, 5
        )
        for c in range(5):
            gen, dep, out = [fsum(vals[:, l, c]) for l in range(3)]
            tables["sources"].append(
                {
                    "id": i,
                    "source_ofe": k,
                    "particle": c + 1,
                    "generation_kg": gen,
                    "deposited_kg": dep,
                    "delivered_kg": out,
                    "residual_kg": fsum([gen, -dep, -out]),
                    "local_bed_kg": stock[k - 1, c],
                }
            )
    return (
        daily,
        ops,
        {
            "records": rows,
            "blend_scalar_kg": max_scalar,
            "keys": len(sources),
            "local_kg": maxlocal,
            "source_link_kg": maxlink,
            "source_kg": maxsource,
            "bed_kg": maxbed,
        },
    )


def windows(start, n, i):
    for j in range(0, n, 7):
        yield j, min(j + 7, n), "week"
    yield 0, n, "history"
    for y, d in FOCUS[i]:
        j = (date(y, 1, 1) - start).days + d - 1
        yield j - 1, j + 7, "event"


def classes(i, start, windows, daily, ops, x, tables):
    maxrel = limited = zero = cnt = 0
    drift = np.zeros(6)
    for lo, hi, label in windows:
        a = daily[lo:hi]
        for c in range(6):
            sel = c if c < 5 else slice(None)
            gen, sink, change, out = [fsum(a[:, l, sel].flat) for l in range(4)]
            op = fsum(x[lo - 1, :-1, -1, 20:25][:, sel].flat) if lo else 0.0
            end = fsum(x[hi - 1, :-1, -1, 20:25][:, sel].flat)
            err = fsum([op, gen, -sink, -out, -end])
            scale = max(gen, sink + out, abs(end - op))
            count = int(ops[lo:hi].sum())
            bound = gamma(count, U) * (op + gen + sink + out + end)
            assert abs(err) <= bound and abs(err) <= GOAL * scale, (
                i,
                label,
                lo,
                c,
                err,
                scale,
                bound,
            )
            if label == "week":
                drift[c] += err
            cnt += 1
            limited += bound > GOAL * scale
            if not scale:
                zero += 1
            rel = abs(err) / scale if scale else 0.0
            maxrel = max(maxrel, rel)
            if scale or label != "week":
                tables["balances"].append(
                    {
                        "id": i,
                        "window": label,
                        "first": calendar(start, lo),
                        "last": calendar(start, hi - 1),
                        "particle": c + 1 if c < 5 else "all",
                        "opening_kg": op,
                        "generation_kg": gen,
                        "deposition_kg": sink,
                        "bed_change_kg": change,
                        "export_kg": out,
                        "closing_kg": end,
                        "residual_kg": err,
                        "scale_kg": scale,
                        "relative": rel if scale else "",
                        "bound_kg": bound,
                    }
                )
    return {
        "balances": cnt,
        "zero": zero,
        "max_relative": maxrel,
        "limited": limited,
        "weekly_drift_kg": drift[5],
    }


def analyze(root, pilot, ids):
    tables = defaultdict(list)
    controls = base.read(S3 / "periods.csv")
    s3.NAMES = RULES
    for i in ids:
        print(i, flush=True)
        start = date(int(base.timing.CASES[i]["first_year"]), 1, 1)
        x = check(root / str(i), i)
        n, m = x.shape[:2]
        log = root / str(i) / "log"
        if i == 1641:
            phase(root)
            selected = root / "original"
            with log.open() as stream, selected.open("w") as dest:
                active = True
                for line in stream:
                    if line.startswith("SHIFT "):
                        active = False
                    if line.startswith("DONE"):
                        active = True
                    if active:
                        dest.write(line)
            log = selected
        periods = list(windows(start, n, i))
        for name, a, counts, clock, dry, local in s3.parse(i, start, log, x, tables):
            t, dt, mass, link = s3.aggregate(x, a, clock)
            assert not x[:, -1, :, 1][clock == 60].any()
            calls = counts.sum(axis=1)
            load = x[:, -1, :, 15:20].sum(-1)
            if name == "outlet":
                reference = load
                row = next(
                    r
                    for r in base.read(S3 / "checks.csv")
                    if int(r["id"]) == i and r["rule"] == name
                )
                assert int(calls.sum()) == int(row["solves"])
            for lo, hi, label in periods:
                s3.s2.budget(i, start, x, lo, hi, label, calls)
                if label == "week":
                    continue
                v = period(i, start, x, lo, hi, label)
                peak = s3.peaks(start, lo, hi, t, dt, mass)
                assert peak["peak_confirmed"]
                if name == "outlet":
                    r = next(
                        r
                        for r in controls
                        if int(r["id"]) == i
                        and r["rule"] == name
                        and v["first"] == r["first"]
                    )
                    assert all(str(val) == r[k] for k, val in {**v, **peak}.items())
                days = load[lo:hi].sum(-1)
                ref = reference[lo:hi].sum(-1)
                j = abs(days - ref).argmax()
                tables["periods"].append(
                    dict(
                        rule=name,
                        **v,
                        **peak,
                        abs_S3_daily_kg=fsum(abs(days - ref)),
                        largest_S3_day=calendar(start, lo + j)
                        if days[j] != ref[j]
                        else "",
                        S3_kg=ref[j],
                        candidate_kg=days[j],
                    )
                )
            if name == "outlet":
                continue
            daily, ops, detail = ledger(root, pilot, i, n, m, start, tables)
            results = classes(i, start, periods, daily, ops, x, tables)
            carry = x[:, :-1, :, 20:25].sum(axis=(1, 3)).ravel()
            changed = (np.diff(clock.ravel()) != 0) & (carry[:-1] > 0)
            tables["checks"].append(
                dict(
                    id=i,
                    S3_solves=row["solves"],
                    solves=calls.sum(),
                    one=counts[:, 0].sum(),
                    five=counts[:, 1].sum(),
                    hour=counts[:, 2].sum(),
                    absorbed=dry,
                    max_link_kg=link,
                    changes_with_mass=changed.sum(),
                    changed_kg=fsum(carry[:-1][changed]),
                    changed_midnight_kg=fsum(carry[:-1][23::24][changed[23::24]]),
                    midnight_kg=fsum(carry[23::24]),
                    **detail,
                    **results,
                )
            )
            print(i, tables["checks"][-1], flush=True)
    if 1143 in ids:
        control = [r for r in base.read(S3 / "stations.csv") if r["rule"] == "outlet"]
        assert [
            {k: str(v) for k, v in row.items()}
            for row in tables["stations"]
            if row["rule"] == "outlet"
        ] == control
    for key, rows in tables.items():
        if rows:
            write(root, key, rows)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    analyze(Path(sys.argv[1]), Path(sys.argv[2]), base.IDS)
