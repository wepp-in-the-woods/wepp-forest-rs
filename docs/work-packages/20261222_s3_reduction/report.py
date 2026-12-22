"""Manual S3 comparisons and independent class link readback."""

import sys
from array import array
from datetime import date
from math import fsum
from pathlib import Path

import numpy as np
from reduce import base

# isort: split
import readback as s2
from compare import FOCUS, calendar, check, gamma, period, write

NAMES = ["fixed5", "fixed1", "forcing", "edges", "pulse", "outlet"]


def parse(i, start, log, x, tables):
    records = {name: array("d") for name in NAMES}
    counts = {name: np.zeros((len(x), 3), dtype=int) for name in NAMES}
    clocks = {name: np.zeros((len(x), 24), dtype=int) for name in NAMES}
    seen = {name: np.zeros(x.shape[:3], dtype=bool) for name in NAMES}
    dry = dict.fromkeys(NAMES, 0)
    maxima = dict.fromkeys(NAMES, 0.0)
    active = x[..., 0] + x[..., 1] + x[..., 3] > 0
    clean = str.maketrans("[],", "   ")
    stress = base.read(Path(s2.__file__).with_name("pulse.csv"))
    grid = []
    pulse = None
    with log.open() as f:
        for line in f:
            if line.startswith("BINS "):
                _, name, d, k, dt, h, n, b, error = line.split()
                j = int(d) - 1
                k, h, dt, n, b = map(int, (k, h, dt, n, b))
                assert clocks[name][j, h] in (0, dt)
                clocks[name][j, h] = dt
                assert not seen[name][j, k - 1, h] and 0 <= b <= n <= 60 // dt
                seen[name][j, k - 1, h] = True
                counts[name][j, (1, 5, 60).index(dt)] += n
                dry[name] += b
                maxima[name] = max(maxima[name], float(error))
            elif line.startswith("MASS "):
                values = line.translate(clean).split()
                records[values[1]].extend(map(float, values[2:]))
            elif line.startswith("GRID "):
                grid.append(line.split()[1:])
            elif line.startswith("ACCEPT "):
                _, name, d, k, dt, t, used = line.split()
                assert [int(row[0]) for row in grid] == [100, 200, 400, 800, 1600]
                for (
                    cells,
                    res,
                    scale,
                    limit,
                    _,
                    qin,
                    qout,
                    mass,
                    export,
                    det,
                    dep,
                    err,
                ) in grid:
                    ratio = float(res) / float(scale)
                    assert int(cells) < int(used) or ratio <= float(limit)
                    tables["stations"].append(
                        {
                            "id": i,
                            "rule": name,
                            "date": calendar(start, int(d) - 1),
                            "ofe": k,
                            "minutes": dt,
                            "start_min": t,
                            "cells": cells,
                            "relative": ratio,
                            "used": cells == used,
                            "qin_m2_s": qin,
                            "qout_m2_s": qout,
                            "incoming_kg": mass,
                            "export_kg": export,
                            "det_kg": det,
                            "dep_kg": dep,
                            "balance_kg": err,
                        }
                    )
                grid.clear()
            elif i == 1641 and line.startswith("PULSE "):
                assert pulse is None
                pulse = line.split()[1:]
            elif i == 1641 and line.startswith("PULSE_END "):
                name, dt, t, runon, face, mass = pulse
                _, det, dep, export = line.split()
                control = next(
                    r for r in stress if r["minutes"] == dt and r["start_min"] == t
                )
                assert all(
                    float(control[field]) == float(v)
                    for field, v in zip(
                        [
                            "accepted_m3",
                            "direct_m3",
                            "incoming_kg",
                            "det_kg",
                            "dep_kg",
                            "export_kg",
                        ],
                        [runon, face, mass, det, dep, export],
                        strict=True,
                    )
                )
                tables["pulse"].append({"rule": name, **control})
                pulse = None
    assert not grid and pulse is None
    for name in NAMES:
        assert np.array_equal(seen[name], active)
        a = np.frombuffer(records.pop(name), dtype=float).reshape(-1, 22)
        assert np.isfinite(a).all() and (a >= 0).all()
        yield name, a, counts[name], clocks[name], dry[name], maxima[name]


def aggregate(x, a, clock):
    # A slot key is the exact start minute and receiving OFE.
    # A departing endpoint advances by its donor's duration, even
    # if the next duration changes or the day rolls over.
    n, m = x.shape[:2]
    day, k, dt, t = a[:, :4].astype(int).T
    j = day - 1
    h = t // 60
    assert (
        (j >= 0)
        & (j < n)
        & (k >= 1)
        & (k <= m)
        & (t < 1440)
        & (dt > 0)
        & (t % dt == 0)
        & (clock[j, h] == dt)
    ).all()
    when = j * 1440 + t
    idx = when * m + k - 1
    assert len(np.unique(idx)) == len(idx)
    donor = k < m
    same = idx[donor] + 1
    keys = np.concatenate([idx, same, same, same + dt[donor] * m])
    terms = np.concatenate(
        [a[:, 7:12], -a[donor, 12:17], a[donor, 17:22], -a[donor, 17:22]]
    )
    keys, inv = np.unique(keys, return_inverse=True)
    r = np.zeros((len(keys), 5))
    scale = np.zeros_like(r)
    np.add.at(r, inv, terms)
    np.add.at(scale, inv, abs(terms))
    assert (abs(r) <= gamma(12, 2**-53) * scale).all()
    x[..., 7:25] = 0
    np.add.at(x, (j, k - 1, h, slice(7, 20)), a[:, 4:17])
    last = (t + dt) % 60 == 0
    x[j[last], k[last] - 1, h[last], 20:25] = a[last, 17:22]
    assert not x[x[..., 1] == 0, 15:20].any()
    toe = k == m
    return when[toe], dt[toe], a[toe, 12:17].sum(-1), abs(r).max(initial=0.0)


def peaks(start, lo, hi, t, dt, m):
    sel = (t >= lo * 1440) & (t < hi * 1440)
    t, dt, m = t[sel], dt[sel], m[sel]
    native, stamp = s2.peak_rate(start, 1, t, m / dt)
    # Only the one- and five-minute parts resolve five-minute peaks.
    # A complete hour supplies a conservative upper bound on any
    # unresolved five-minute mass in that hour.
    upper = m[dt == 60].max(initial=0.0) * 12
    fine = dt <= 5
    bins, inv = np.unique(t[fine] // 5, return_inverse=True)
    summed = np.zeros(len(bins))
    np.add.at(summed, inv, m[fine])
    p5, at = s2.peak_rate(start, 5, bins, summed)
    return {
        "bin_peak_kg_h": native,
        "bin_start": stamp,
        "resolved_5min_peak_kg_h": p5,
        "resolved_start": at,
        "unresolved_upper_kg_h": upper,
        "peak_confirmed": upper <= p5,
    }


def analyze(root, ids):
    ref = Path(s2.__file__).parent
    controls = base.read(ref / "periods.csv")
    tables = {
        k: []
        for k in [
            "checks",
            "periods",
            "changes",
            "ofes",
            "classes",
            "budgets",
            "events",
            "stations",
            "pulse",
        ]
    }
    for i in ids:
        print(i, flush=True)
        start = date(int(base.timing.CASES[i]["first_year"]), 1, 1)
        x = check(root / str(i), i)
        n, m = x.shape[:2]
        windows = [(0, n, "history")]
        for y, d in FOCUS[i]:
            j = (date(y, 1, 1) - start).days + d - 1
            windows.append((j - 1, j + 7, "event"))
        loads = {}
        for name, a, counts, clock, dry, local in parse(
            i, start, root / str(i) / "log", x, tables
        ):
            t, dt, mass, link = aggregate(x, a, clock)
            print(name, counts.sum(), fsum(mass), flush=True)
            key = {"id": i, "rule": name}
            loads[name] = x[:, -1, :, 15:20].sum(-1)
            calls = counts.sum(axis=-1)
            weekly = [
                s2.budget(i, start, x, j, min(n, j + 7), "week", calls)
                for j in range(0, n, 7)
            ]
            rows = weekly.copy()
            for lo, hi, label in windows:
                p = period(i, start, x, lo, hi, label)
                if name.startswith("fixed"):
                    control = next(
                        r
                        for r in controls
                        if int(r["id"]) == i
                        and r["first"] == p["first"]
                        and r["minutes"] == name[5:]
                    )
                    assert all(str(v) == control[k] for k, v in p.items()), (
                        i,
                        name,
                        p["first"],
                    )
                peaks_in_window = peaks(start, lo, hi, t, dt, mass)
                if name.startswith("fixed"):
                    assert int(clock.max()) == int(name[5:])
                    assert peaks_in_window["bin_start"] == control["bin_start"]
                    assert abs(
                        peaks_in_window["bin_peak_kg_h"]
                        - float(control["bin_peak_kg_h"])
                    ) <= gamma(4, 2**-53) * float(control["bin_peak_kg_h"])
                tables["periods"].append({**key, **p, **peaks_in_window})
                rows.append(s2.budget(i, start, x, lo, hi, label, calls))
                for k in range(5):
                    tables["classes"].append(
                        {
                            **key,
                            "window": label,
                            "first": p["first"],
                            "last": p["last"],
                            "particle": k + 1,
                            "export_kg": fsum(x[lo:hi, -1, :, 15 + k].flat),
                        }
                    )
            tables["budgets"].extend(
                {**key, **row}
                for row in rows
                if row["window"] != "week"
                or row["scale_kg"]
                or row["opening_kg"]
                or row["closing_kg"]
            )
            # Unlike a fixed clock, sediment can pass an hour boundary
            # where donor and receiving durations differ.
            carry = x[:, :-1, :, 20:25].sum(axis=(1, 3)).ravel()
            changed = np.diff(clock.ravel()) != 0
            crossing = changed & (carry[:-1] > 0)
            assert (clock.ravel()[1:][crossing] > 0).all()
            if name == "outlet":
                assert not x[:, -1, :, 1][clock == 60].any()
            tables["checks"].append(
                {
                    **key,
                    "solves": calls.sum(),
                    "one": counts[:, 0].sum(),
                    "five": counts[:, 1].sum(),
                    "hour": counts[:, 2].sum(),
                    "absorbed": dry,
                    "max_local_kg": local,
                    "max_link_kg": link,
                    "hour_carry_kg": fsum(x[:, :-1, :, 20:25].flat),
                    "changes_with_mass": int(crossing.sum()),
                    "changed_carry_kg": fsum(carry[:-1][crossing]),
                    "changed_midnight_kg": fsum(carry[:-1][23::24][crossing[23::24]]),
                    "coarse_outlet_kg": fsum(loads[name][clock == 60]),
                    "midnight_kg": fsum(x[:, :-1, -1, 20:25].flat),
                    "terminal_kg": rows[len(weekly)]["closing_kg"],
                    "windows": len(rows),
                    "zero": sum(r["scale_kg"] == 0 for r in rows),
                    "max_relative": max(r["relative"] or 0 for r in rows),
                    "limited": sum(
                        r["bound_kg"] > r["scale_kg"] * s2.s1.GOAL for r in rows
                    ),
                    "weekly_drift_kg": fsum(r["residual_kg"] for r in weekly),
                }
            )
            for k in range(m):
                q = x[:, k]
                tables["ofes"].append(
                    {
                        **key,
                        "ofe": k + 1,
                        "det_kg": fsum(q[:, :, 7].flat),
                        "dep_kg": fsum(q[:, :, 8].flat),
                        "interrill_kg": fsum(q[:, :, 9].flat),
                        "incoming_kg": fsum(q[:, :, 10:15].flat),
                        "export_kg": fsum(q[:, :, 15:20].flat),
                    }
                )
        for lo, hi, label in windows:
            for name in NAMES[2:]:
                for target in NAMES[:2]:
                    c = loads[name][lo:hi]
                    f = loads[target][lo:hi]
                    delta = c.sum(-1) - f.sum(-1)
                    j = abs(delta).argmax()
                    tables["changes"].append(
                        {
                            "id": i,
                            "window": label,
                            "first": calendar(start, lo),
                            "last": calendar(start, hi - 1),
                            "rule": name,
                            "target": target,
                            "rule_kg": fsum(c.flat),
                            "target_kg": fsum(f.flat),
                            "delta_kg": fsum(delta),
                            "abs_daily_kg": fsum(abs(delta)),
                            "abs_hourly_kg": fsum(abs(c - f).flat),
                            "largest_day": calendar(start, lo + j) if delta[j] else "",
                            "rule_day_kg": c[j].sum(),
                            "target_day_kg": f[j].sum(),
                        }
                    )
            if label == "event":
                for j in range(lo, hi):
                    for h in range(24):
                        z = x[j, -1, h]
                        if z[0] + z[1] + z[3] + z[25:30].sum() > 0 or any(
                            b[j, h] for b in loads.values()
                        ):
                            tables["events"].append(
                                {
                                    "id": i,
                                    "date": calendar(start, j),
                                    "hour": h + 1,
                                    "direct_m3": z[1],
                                    "return_m3": z[3],
                                    **{k + "_kg": v[j, h] for k, v in loads.items()},
                                }
                            )
        del x
    # Compare all fixed control histories to the S2 files, including
    # every full-period class total and both station trials on 1143.
    for kind, fields in [
        ("checks", ["solves", "absorbed", "midnight_kg", "terminal_kg"]),
        ("classes", ["window", "first", "particle", "export_kg"]),
        ("ofes", ["ofe", "det_kg", "dep_kg", "export_kg"]),
        (
            "stations",
            [
                "date",
                "ofe",
                "minutes",
                "start_min",
                "cells",
                "relative",
                "used",
                "export_kg",
            ],
        ),
    ]:
        controls = base.read(ref / (kind + ".csv"))
        for name in NAMES[:2]:
            actual = [
                (str(v["id"]), *[str(v[k]) for k in fields])
                for v in tables[kind]
                if v["rule"] == name
            ]
            expected = [
                (v["id"], *[v[k] for k in fields])
                for v in controls
                if v["minutes"] == name[5:] and int(v["id"]) in ids
            ]
            assert sorted(actual) == sorted(expected), (kind, name)
    for k, rows in tables.items():
        if rows:
            write(root, k, rows)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    analyze(Path(sys.argv[1]), base.IDS)
