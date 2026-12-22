"""Independent S1 readback. All sediment in kg, water in m3 unless noted."""

import csv
import hashlib
import sys
from datetime import date, timedelta
from math import fsum
from pathlib import Path

import numpy as np
from replay import HERE, IDS, REFERENCE, products, read, timing

# isort: split
from audit import FOCUS, GOAL, gamma
from verify import counters, events


def write(root, name, rows):
    with (root / (name + ".csv")).open("w") as stream:
        w = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def check(d, i):
    control = next(
        r
        for r in read(HERE.parent / "20261222_s0_water/verified.csv")
        if int(r["id"]) == i
    )
    log = d / "log"
    expected = {
        r["path"]: r["sha256"]
        for r in read(REFERENCE / "products.csv")
        if int(r["id"]) == i
    }
    assert products(d) == expected, i
    daily = hashlib.sha256()
    direct = []
    for line in events(log):
        daily.update(line.encode())
        if line.startswith("HOURS "):
            direct.append(np.fromstring(line.split(" [")[3].split("]")[0], sep=","))

    assert daily.hexdigest() == control["daily_sha256"], i
    assert counters(log) == [
        int(control[k])
        for k in [
            "wave_digest",
            "full_erosion",
            "full_wq",
            "full_records",
            "pass_days",
            "steps",
            "visits",
            "packet_records",
        ]
    ], i
    n = int(control["days"])
    m = int(timing.CASES[i]["ofes"])
    hours = np.zeros((n, m, 24, 40))
    prev = (0, 0, 0)
    table = str.maketrans("[],", "   ")
    with log.open() as lines:
        for line in lines:
            if not line.startswith("S1 "):
                continue
            values = line.translate(table).split()
            idx = tuple(map(int, values[1:4]))
            assert prev < idx and min(idx) > 0, idx
            prev = idx
            hours[tuple(k - 1 for k in idx)] = values[4:]
    assert np.isfinite(hours).all() and hours.min() >= 0
    assert np.array_equal(hours[..., 4], np.asarray(direct).reshape(n, m, 24)), i
    return hours


def calendar(start, j):
    return (start + timedelta(days=int(j))).strftime("%Y/%j").zfill(8)


def period(i, start, x, lo, hi, label):
    a = x[lo:hi]
    row = {
        "id": i,
        "window": label,
        "first": calendar(start, lo),
        "last": calendar(start, hi - 1),
    }
    toe = a[:, -1]
    water = toe[:, :, 1] + toe[:, :, 3]
    row["water_m3"] = fsum(water.flat)
    row["return_m3"] = fsum(toe[:, :, 3].flat)
    wave = toe[:, :, 15:20].sum(-1)
    ref = toe[:, :, 25:30].sum(-1)
    dry = (toe[:, :, 5] == 0) & (toe[:, :, 1] > 0)
    direct = x[:, -1, :, 1].ravel()
    prev = np.r_[0.0, direct[:-1]][lo * 24 : hi * 24].reshape(-1, 24)
    falling = dry & (toe[:, :, 6] == 0) & (toe[:, :, 1] < prev)
    row["recession_hours"] = np.count_nonzero(falling)
    row["recession_m3"] = fsum(toe[:, :, 1][falling])

    # Close the falling-hour difference at the last OFE. Sum changes
    # per selected hour since these hours need not be contiguous.
    for field, col in [
        ("ref_arrivals", slice(30, 35)),
        ("wave_arrivals", slice(10, 15)),
        ("ref_det", slice(35, 37)),
        ("wave_det", 7),
        ("ref_dep", 37),
        ("wave_dep", 8),
    ]:
        row[field + "_recession_kg"] = fsum(toe[:, :, col][falling].flat)
    row["ref_storage_change_recession_kg"] = fsum(
        (toe[:, :, 39] - toe[:, :, 38])[falling]
    )

    def stamp(j):
        return calendar(start, lo + j // 24) + f"/{j % 24 + 1:02}"

    for slug, m in [("ref", ref), ("wave", wave)]:
        row[slug + "_kg"] = fsum(m.flat)
        row[slug + "_peak_kg_h"] = m.max()
        row[slug + "_peak_at"] = stamp(m.argmax()) if m.max() > 0 else ""
        row[slug + "_dry_direct_kg"] = fsum(m[dry])
        row[slug + "_recession_kg"] = fsum(m[falling])
        row[slug + "_positive_hours"] = np.count_nonzero(m)
        row[slug + "_tv_kg"] = fsum(np.abs(np.diff(m.ravel())))
    delta = wave.sum(-1) - ref.sum(-1)
    j = int(np.abs(delta).argmax())
    row["sum_abs_daily_kg"] = fsum(abs(delta))
    row["sum_abs_hourly_kg"] = fsum(abs(wave - ref).flat)
    row["largest_day"] = calendar(start, lo + j) if delta[j] else ""
    row["ref_day_kg"] = fsum(ref[j])
    row["wave_day_kg"] = fsum(wave[j])
    row["wave_det_kg"] = fsum(a[:, :, :, 7].flat)
    row["wave_dep_kg"] = fsum(a[:, :, :, 8].flat)
    row["wave_ir_kg"] = fsum(a[:, :, :, 9].flat)
    row["ref_det_kg"] = fsum(a[:, :, :, 35:37].flat)
    row["ref_dep_kg"] = fsum(a[:, :, :, 37].flat)
    row["ref_ir_kg"] = fsum(a[:, :, :, 35].flat)
    return row


def budget(i, start, x, lo, hi, label):
    # Only the inter-OFE end packets remain in transit. The final
    # OFE's complete export leaves the hill in its production hour.
    a = x[lo:hi]
    initial = fsum(x[lo - 1, :-1, -1, 20:25].flat) if lo else 0.0
    final = fsum(x[hi - 1, :-1, -1, 20:25].flat)
    det = fsum(a[:, :, :, 7].flat)
    dep = fsum(a[:, :, :, 8].flat)
    export = fsum(a[:, -1, :, 15:20].flat)
    residual = fsum([initial, det, -final, -dep, -export])
    scale = max(det, dep + export, abs(final - initial))
    # Per hourly solve, 100 successive station differences, scale,
    # sign and sum, 5 class conversions, splits and link sums.
    bound = gamma((100 * 4 + 5 * 8) * a.shape[1] * 24 * (hi - lo), 2**-53) * (
        initial + final + det + dep + export
    )
    assert abs(residual) <= bound and (not scale or abs(residual) <= scale * GOAL), (
        i,
        lo,
        hi,
        residual,
        scale,
        bound,
    )
    return {
        "id": i,
        "window": label,
        "first": calendar(start, lo),
        "last": calendar(start, hi - 1),
        "opening_kg": initial,
        "det_kg": det,
        "dep_kg": dep,
        "export_kg": export,
        "closing_kg": final,
        "residual_kg": residual,
        "scale_kg": scale,
        "relative": abs(residual) / scale if scale else "",
        "bound_kg": bound,
    }


def diagnostics(i, x):
    n, m = x.shape[:2]
    # Time-major, retain all dry hours so previous-hour carry goes
    # through midnight and cannot jump to the next active hour.
    z = x.transpose(0, 2, 1, 3).reshape(n * 24, m, -1)
    assert not z[:, 0, 0].any() and not z[:, 0, 10:15].any()
    assert not z[z[:, :, 1] == 0, 15:20].any()
    assert np.all(z[:, :, 1] >= z[:, :, 2])
    late = z[:, :-1, 20:25]
    prior = np.zeros_like(late)
    prior[1:] = late[:-1]
    a = z[:, 1:, 10:15]
    exported = z[:, :-1, 15:20]
    error = abs(exported + prior - a - late)
    # One normalization, two proportional splits and one merge.
    assert (error <= gamma(12, 2**-53) * (exported + prior + a + late)).all(), i
    entered = z[:, :, 10:15].sum(-1)
    spent = z[:, :, 15:20].sum(-1) + z[:, :, 8]
    supply = entered + z[:, :, 7]
    local = supply - spent
    assert (abs(local) <= gamma(100 * 4 + 5 * 8, 2**-53) * (supply + spent)).all(), (
        i,
        abs(local).max(),
    )
    d = {
        "id": i,
        "hours": n * m * 24,
        "solves": np.count_nonzero((z[:, :, 0] > 0) | (z[:, :, 1] > 0)),
        "absorbed": np.count_nonzero((z[:, :, 0] > 0) & (z[:, :, 1] == 0)),
        "return_only": np.count_nonzero((z[:, :, 1] == 0) & (z[:, :, 3] > 0)),
        "max_local_kg": abs(local).max(),
        "max_class_link_kg": error.max(initial=0.0),
        "hour_carry_kg": fsum(late.flat),
        "midnight_carry_kg": fsum(late[23::24].flat),
        "terminal_transit_kg": fsum(late[-1].flat),
    }
    return d


def dry(d, i, start, expected):
    controls = []
    test = None
    count = 0
    with (d / "log").open() as f:
        for line in f:
            if line.startswith("LENGTH "):
                assert test is None
                test = line.split()[1:]
            if not line.startswith("END "):
                continue
            count += 1
            _, j, k, t, water, load, strip, cells, export = line.split()
            assert float(export) == 0.0 and int(strip) < int(cells)
            if test:
                rounded, length, qin, station, mass, below, exact, above = test
                assert float(exact) == float(below) == 0
                assert float(mass) > 0 and float(above) > 0
                assert float(rounded) > float(length) and float(station) > 0
                controls.append(
                    {
                        "id": i,
                        "date": calendar(start, int(j) - 1),
                        "ofe": k,
                        "hour": t,
                        "accepted_m3": water,
                        "in_kg": load,
                        "length_m": length,
                        "rounded_m": rounded,
                        "qin_m2_s": qin,
                        "in_station_kg": station,
                        "mixed_kg": mass,
                        "below_kg": below,
                        "exact_kg": exact,
                        "above_kg": above,
                        "first_blocked_strip": int(strip) + 1,
                        "cells": cells,
                    }
                )
                test = None
    assert test is None and count == expected
    return controls


def series(i, start, x, lo, hi):
    for j in range(lo, hi):
        for h, r in enumerate(x[j, -1]):
            if not r.any():
                continue
            yield {
                "id": i,
                "date": calendar(start, j),
                "hour": h + 1,
                "accepted_m3": r[0],
                "direct_m3": r[1],
                "endpoint_m3": r[2],
                "return_m3": r[3],
                "local_rain_m": r[5],
                "local_excess_m": r[6],
                "ref_kg": fsum(r[25:30]),
                "wave_kg": fsum(r[15:20]),
                "ref_initial_kg": r[38],
                "ref_final_kg": r[39],
                "ref_accepted_kg": fsum(r[30:35]),
                "wave_accepted_kg": fsum(r[10:15]),
                "ref_interrill_kg": r[35],
                "wave_interrill_kg": r[9],
                "ref_rill_kg": r[36],
                "ref_dep_kg": r[37],
                "wave_det_kg": r[7],
                "wave_dep_kg": r[8],
            }


def compare(root, ids):
    hourly = []
    stats, periods, budgets, classes, ends, ofes = [], [], [], [], [], []
    for i in ids:
        print(i, flush=True)
        case = timing.CASES[i]
        start = date(int(case["first_year"]), 1, 1)
        x = check(root / str(i), i)
        n = len(x)
        stats.append(diagnostics(i, x))
        failures = dry(root / str(i), i, start, stats[-1]["absorbed"])
        ends.extend(failures)
        stats[-1].update(
            mixed_failures=len(failures),
            mixed_export_kg=fsum(float(a["mixed_kg"]) for a in failures),
        )
        windows = [(0, n, "history")]
        for year, julian in FOCUS[i]:
            j = (date(year, 1, 1) - start).days + julian - 1
            windows.append((j - 1, j + 7, "event"))
        for lo, hi, label in windows:
            r = period(i, start, x, lo, hi, label)
            periods.append(r)
            if label == "event":
                hourly.extend(series(i, start, x, lo, hi))
            if label == "history":
                control = next(
                    t
                    for t in read(REFERENCE / "totals.csv")
                    if int(t["id"]) == i and t["focus"] == "all"
                )
                for key, field in [
                    ("ref_kg", "export_kg"),
                    ("water_m3", "out_m3"),
                    ("return_m3", "return_m3"),
                ]:
                    assert (
                        abs(r[key] - float(control[field]))
                        <= gamma(n * 24, 2**-53) * r[key]
                    ), (i, key, r[key], control[field])
            budgets.append(budget(i, start, x, lo, hi, label))
            for k in range(5):
                ref = x[lo:hi, -1, :, 25 + k]
                wave = x[lo:hi, -1, :, 15 + k]
                classes.append(
                    {
                        "id": i,
                        "window": label,
                        "first": r["first"],
                        "last": r["last"],
                        "particle": k + 1,
                        "ref_kg": fsum(ref.flat),
                        "wave_kg": fsum(wave.flat),
                        "sum_abs_daily_kg": fsum(abs(ref.sum(-1) - wave.sum(-1))),
                    }
                )
        weeks = [budget(i, start, x, j, min(n, j + 7), "week") for j in range(0, n, 7)]
        budgets.extend(weeks)
        stats[-1]["weekly_drift_kg"] = fsum(r["residual_kg"] for r in weeks)
        for k in range(x.shape[1]):
            h = x[:, k]
            ref = h[:, :, 25:30].sum((1, 2))
            wave = h[:, :, 15:20].sum((1, 2))
            j = int(abs(ref - wave).argmax())
            ofes.append(
                {
                    "id": i,
                    "ofe": k + 1,
                    "ref_kg": fsum(ref),
                    "wave_kg": fsum(wave),
                    "ref_det_kg": fsum(h[:, :, 35:37].flat),
                    "wave_det_kg": fsum(h[:, :, 7].flat),
                    "ref_dep_kg": fsum(h[:, :, 37].flat),
                    "wave_dep_kg": fsum(h[:, :, 8].flat),
                    "largest_day": calendar(start, j) if ref[j] != wave[j] else "",
                    "ref_day_kg": ref[j],
                    "wave_day_kg": wave[j],
                    "sum_abs_daily_kg": fsum(abs(ref - wave)),
                }
            )
        print(stats[-1], flush=True)
        del x
    for name, rows in [
        ("checks", stats),
        ("periods", periods),
        ("budgets", budgets),
        ("classes", classes),
        ("dry", ends),
        ("ofes", ofes),
        ("events", hourly),
    ]:
        if rows:
            write(root, name, rows)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run S1 with assertions enabled")
    compare(Path(sys.argv[1]), IDS)
