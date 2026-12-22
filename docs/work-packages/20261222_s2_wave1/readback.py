"""Compare archived S2 sweeps at fixed water and verify the S1 control."""

import itertools
import sys
from datetime import date
from math import fsum
from pathlib import Path

import numpy as np
from sweep import base

# isort: split
import compare as s1
from compare import FOCUS, calendar, gamma, write

MINUTES = [60, 30, 15, 10, 5, 1]


def read_bins(log, x):
    # Sparse mineral records. Empty intervals implicitly have five zeros.
    data = {dt: [] for dt in MINUTES[1:]}
    counts = {dt: np.zeros(len(x), dtype=int) for dt in data}
    dry = {dt: 0 for dt in data}
    maxima = {dt: 0.0 for dt in data}
    active = set(map(tuple, np.argwhere((x[..., 0] + x[..., 1] + x[..., 3]) > 0)))
    seen = {dt: set() for dt in data}
    clean = str.maketrans("[],", "   ")
    with log.open() as f:
        for line in f:
            if line.startswith("MASS "):
                r = line.translate(clean).split()
                data[int(r[3])].append(list(map(float, r[1:])))
            elif line.startswith("BINS "):
                _, day, k, dt, h, n, b, error = line.split()
                dt = int(dt)
                j = int(day) - 1
                key = (j, int(k) - 1, int(h))
                assert key not in seen[dt] and 0 <= int(b) <= int(n) <= 60 // dt
                seen[dt].add(key)
                counts[dt][j] += int(n)
                dry[dt] += int(b)
                maxima[dt] = max(maxima[dt], float(error))
    for dt, records in data.items():
        assert seen[dt] == active
        a = np.array(records).reshape(-1, 22)
        assert np.isfinite(a).all() and (a >= 0).all()
        yield dt, a, counts[dt], dry[dt], maxima[dt]


def aggregate(x, a, dt):
    n, m = x.shape[:2]
    day, k, step, minute = a[:, :4].astype(int).T
    j = day - 1
    h = minute // 60
    assert (
        (j >= 0)
        & (j < n)
        & (k >= 1)
        & (k <= m)
        & (step == dt)
        & (minute % dt == 0)
        & (minute < 1440)
    ).all()
    # A complete class ledger keyed to exact receiving bins. Include
    # zero rows after the last day so a lost closing transfer is visible.
    t = (1440 * j + minute) // dt
    idx = t * m + k - 1
    assert len(np.unique(idx)) == len(idx)
    donor = k < m
    same = idx[donor] + 1
    following = same + m
    terms = np.concatenate(
        [a[:, 7:12], -a[donor, 12:17], a[donor, 17:22], -a[donor, 17:22]]
    )
    keys = np.concatenate([idx, same, same, following])
    keys, inv = np.unique(keys, return_inverse=True)
    residual = np.zeros((len(keys), 5))
    scale = np.zeros_like(residual)
    np.add.at(residual, inv, terms)
    np.add.at(scale, inv, abs(terms))
    assert (abs(residual) <= gamma(12, 2**-53) * scale).all(), (dt, abs(residual).max())
    x[..., 7:25] = 0
    np.add.at(x, (j, k - 1, h, slice(7, 20)), a[:, 4:17])
    last = (minute + dt) % 60 == 0
    x[j[last], k[last] - 1, h[last], 20:25] = a[last, 17:22]
    assert not x[x[..., 1] == 0, 15:20].any()
    toe = k == m
    return t[toe], a[toe, 12:17].sum(axis=1), abs(residual).max(initial=0.0)


def budget(i, start, x, lo, hi, label, solves):
    # S1 hourly sums also include reduction of up to 60 subintervals.
    a = x[lo:hi]
    op = fsum(x[lo - 1, :-1, -1, 20:25].flat) if lo else 0.0
    end = fsum(x[hi - 1, :-1, -1, 20:25].flat)
    gen = fsum(a[..., 7].flat)
    sink = fsum(a[..., 8].flat)
    out = fsum(a[:, -1, :, 15:20].flat)
    err = fsum([op, gen, -sink, -out, -end])
    scale = max(gen, sink + out, abs(end - op))
    ops = (100 * 4 + 5 * 8 + 1) * int(solves[lo:hi].sum())
    bound = gamma(ops, 2**-53) * (op + gen + sink + out + end)
    assert abs(err) <= bound and abs(err) <= scale * s1.GOAL, (
        i,
        lo,
        hi,
        err,
        scale,
        bound,
    )
    return {
        "id": i,
        "window": label,
        "first": calendar(start, lo),
        "last": calendar(start, hi - 1),
        "opening_kg": op,
        "det_kg": gen,
        "dep_kg": sink,
        "export_kg": out,
        "closing_kg": end,
        "residual_kg": err,
        "scale_kg": scale,
        "relative": abs(err) / scale if scale else "",
        "bound_kg": bound,
    }


def lanes(root, i, x):
    d = s1.diagnostics(i, x)
    solves = ((x[..., 0] > 0) | (x[..., 1] > 0)).sum(axis=(1, 2))
    toe = x[:, -1, :, 15:20].sum(-1).ravel()
    t = np.flatnonzero(toe)
    yield (
        60,
        t,
        toe[t],
        solves,
        d["absorbed"],
        d["max_local_kg"],
        d["max_class_link_kg"],
    )
    for dt, a, counts, dry, local in read_bins(root / str(i) / "log", x):
        t, load, link = aggregate(x, a, dt)
        yield dt, t, load, counts, dry, local, link


def trials(root, i, start):
    fields = [
        "cells",
        "residual",
        "scale",
        "limit",
        "kg_per_unit",
        "qin_m2_s",
        "qout_m2_s",
        "incoming_kg",
        "export_kg",
        "det_kg",
        "dep_kg",
        "balance_kg",
    ]
    block = []
    with (root / str(i) / "log").open() as stream:
        for line in stream:
            if line.startswith("GRID "):
                block.append(dict(zip(fields, line.split()[1:], strict=True)))
            elif line.startswith("ACCEPT "):
                _, day, k, dt, t, cells = line.split()
                assert [int(q["cells"]) for q in block] == [100, 200, 400, 800, 1600]
                for q in block:
                    ratio = float(q["residual"]) / float(q["scale"])
                    passed = ratio <= float(q["limit"])
                    if int(q["cells"]) >= int(cells):
                        assert passed
                    yield {
                        "id": i,
                        "date": calendar(start, int(day) - 1),
                        "ofe": k,
                        "minutes": dt,
                        "start_min": t,
                        **q,
                        "relative": ratio,
                        "passed": passed,
                        "used": q["cells"] == cells,
                    }
                block.clear()
        assert not block


def peak_rate(start, dt, bins, mass):
    if not mass.size or not mass.max():
        return 0.0, ""
    pos = mass.argmax()
    when = bins[pos] * dt
    return mass[pos] * (60 / dt), calendar(
        start, when // 1440
    ) + f" {when % 1440 // 60:02}:{when % 60:02}"


def matched_peaks(start, dt, t, load, windows):
    # Integrate the one-minute export into exactly the comparison
    # interval before comparing peak rates or the date of the peak.
    bins, inverse = np.unique(t // dt, return_inverse=True)
    summed = np.zeros(len(bins))
    np.add.at(summed, inverse, load)
    for lo, hi, label in windows:
        sel = (bins * dt >= lo * 1440) & (bins * dt < hi * 1440)
        yield peak_rate(start, dt, bins[sel], summed[sel])


def series(root, ids):
    periods, checks, balances, changes, ofes, particles, events, tails = (
        [],
        [],
        [],
        [],
        [],
        [],
        [],
        [],
    )
    grids = []
    baseline = base.read(base.HERE / "periods.csv")
    for i in ids:
        print(i, flush=True)
        start = date(int(base.timing.CASES[i]["first_year"]), 1, 1)
        grids.extend(trials(root, i, start))
        x = s1.check(root / str(i), i)
        n, m = x.shape[:2]
        windows = [(0, n, "history")]
        for y, jd in FOCUS[i]:
            j = (date(y, 1, 1) - start).days + jd - 1
            windows.append((j - 1, j + 7, "event"))
        loads = {}
        deck_periods = {}
        for dt, t, load, counts, dry, local, link in lanes(root, i, x):
            print(dt, fsum(load), counts.sum(), flush=True)

            weeks = [
                budget(i, start, x, j, min(j + 7, n), "week", counts)
                for j in range(0, n, 7)
            ]
            totals = []
            loads[dt] = x[:, -1, :, 15:20].sum(-1)
            for lo, hi, label in windows:
                r = s1.period(i, start, x, lo, hi, label)
                if dt == 60:
                    old = next(
                        row
                        for row in baseline
                        if int(row["id"]) == i and row["first"] == r["first"]
                    )
                    assert all(str(v) == old[k] for k, v in r.items()), i
                totals.append(budget(i, start, x, lo, hi, label, counts))
                sel = (t * dt >= 1440 * lo) & (t * dt < 1440 * hi)
                rate, stamp = peak_rate(start, dt, t[sel], load[sel])
                item = {"minutes": dt, **r, "bin_peak_kg_h": rate, "bin_start": stamp}
                periods.append(item)
                deck_periods.setdefault(dt, []).append(item)
                for k in range(5):
                    particles.append(
                        {
                            "id": i,
                            "minutes": dt,
                            "window": label,
                            "first": r["first"],
                            "last": r["last"],
                            "particle": k + 1,
                            "export_kg": fsum(x[lo:hi, -1, :, 15 + k].flat),
                        }
                    )
            all_rows = weeks + totals
            balances.extend(
                {"minutes": dt, **row}
                for row in all_rows
                if row["window"] != "week"
                or row["scale_kg"]
                or row["opening_kg"]
                or row["closing_kg"]
            )
            checks.append(
                {
                    "id": i,
                    "minutes": dt,
                    "solves": int(counts.sum()),
                    "absorbed": dry,
                    "max_local_kg": local,
                    "max_link_kg": link,
                    "hour_carry_kg": fsum(x[:, :-1, :, 20:25].flat),
                    "midnight_kg": fsum(x[:, :-1, -1, 20:25].flat),
                    "terminal_kg": totals[0]["closing_kg"],
                    "windows": len(all_rows),
                    "zero": sum(r["scale_kg"] == 0 for r in all_rows),
                    "max_relative": max(r["relative"] or 0 for r in all_rows),
                    "limited": sum(
                        r["bound_kg"] > r["scale_kg"] * s1.GOAL for r in all_rows
                    ),
                    "weekly_drift_kg": fsum(r["residual_kg"] for r in weeks),
                }
            )
            for k in range(m):
                q = x[:, k]
                ofes.append(
                    {
                        "id": i,
                        "minutes": dt,
                        "ofe": k + 1,
                        "det_kg": fsum(q[:, :, 7].flat),
                        "dep_kg": fsum(q[:, :, 8].flat),
                        "interrill_kg": fsum(q[:, :, 9].flat),
                        "incoming_kg": fsum(q[:, :, 10:15].flat),
                        "export_kg": fsum(q[:, :, 15:20].flat),
                    }
                )
        # Last lane is one minute. Preserve its exact clock for comparisons.
        assert dt == 1
        for dt, rows in deck_periods.items():
            for row, (rate, stamp) in zip(
                rows, matched_peaks(start, dt, t, load, windows), strict=True
            ):
                row.update(minute_rebinned_peak_kg_h=rate, minute_rebinned_start=stamp)
        for lo, hi, label in windows:
            for coarse, fine in list(itertools.pairwise(MINUTES)) + [
                (dt, 1) for dt in MINUTES[:-2]
            ]:
                c = loads[coarse][lo:hi]
                f = loads[fine][lo:hi]
                d = c.sum(-1) - f.sum(-1)
                j = abs(d).argmax()
                changes.append(
                    {
                        "id": i,
                        "window": label,
                        "first": calendar(start, lo),
                        "last": calendar(start, hi - 1),
                        "coarse_min": coarse,
                        "fine_min": fine,
                        "coarse_kg": fsum(c.flat),
                        "fine_kg": fsum(f.flat),
                        "coarse_minus_fine_kg": fsum(d),
                        "abs_daily_kg": fsum(abs(d)),
                        "abs_hourly_kg": fsum(abs(c - f).flat),
                        "largest_day": calendar(start, lo + j) if d[j] else "",
                        "coarse_day_kg": c[j].sum(),
                        "fine_day_kg": f[j].sum(),
                        "coarse_peak_kg_h": c.max(),
                        "fine_peak_kg_h": f.max(),
                    }
                )
            if label == "event":
                for j in range(lo, hi):
                    for h in range(24):
                        row = x[j, -1, h]
                        if row[0] + row[1] + row[3] + row[25:30].sum() > 0 or any(
                            b[j, h] for b in loads.values()
                        ):
                            events.append(
                                dict(
                                    id=i,
                                    date=calendar(start, j),
                                    hour=h + 1,
                                    direct_m3=row[1],
                                    return_m3=row[3],
                                    ref_kg=fsum(row[25:30]),
                                    **{f"m{dt}_kg": a[j, h] for dt, a in loads.items()},
                                )
                            )
        with (root / str(i) / "log").open() as f:
            for line in f:
                if line.startswith("TAIL "):
                    _, day, k, dt, t, depth, peak, face, accepted, kg = line.split()
                    tails.append(
                        {
                            "id": i,
                            "date": calendar(start, int(day) - 1),
                            "ofe": k,
                            "minutes": dt,
                            "start_min": t,
                            "depth_m": depth,
                            "f32_rate_m_s": peak,
                            "f64_rate_m_s": float(depth) / (int(dt) * 60),
                            "direct_m3": face,
                            "accepted_m3": accepted,
                            "incoming_kg": kg,
                        }
                    )
        del x
    for name, rows in [
        ("periods", periods),
        ("changes", changes),
        ("budgets", balances),
        ("checks", checks),
        ("classes", particles),
        ("ofes", ofes),
        ("events", events),
        ("tails", tails),
        ("stations", grids),
    ]:
        if rows:
            write(root, name, rows)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    series(Path(sys.argv[1]), base.IDS)
