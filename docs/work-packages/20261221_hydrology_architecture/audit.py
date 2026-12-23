"""Reconstruct contiguous hill budgets and prediction changes from scratch probes."""

import csv
import sys
from datetime import date, timedelta
from math import fsum, isfinite
from pathlib import Path

from bench import CASES
from plan import CHALLENGE, DEVELOPMENT

FOCUS = {
    1: [(4, 353)],
    925: [(2025, 75), (2025, 352)],
    1641: [(8, 130)],
    1617: [(2001, 332), (2002, 25)],
    1660: [(2001, 332), (2002, 25)],
    459: [(2009, 1)],
    485: [(2011, 105)],
    1143: [(2025, 74), (2025, 352)],
}
GOAL = 1e-7


def gamma(n, unit):
    assert n * unit < 1
    return n * unit / (1 - n * unit)


def days(path, idx):
    row = CASES[idx]
    first, years, count = (int(row[k]) for k in ("first_year", "years", "ofes"))
    start = date(first, 1, 1)
    previous = {}
    flow, water, mass = [], [], []
    exits = None
    number = 0
    finished = False
    current = None
    with path.open() as stream:
        for line in stream:
            key = line.split(" ", 1)[0]
            if key == "PROFILE":
                finished = True
            if key not in ("FLOW", "MASS", "WATER", "EXIT"):
                continue
            a = list(map(float, line.translate(STRIP).split()[1:]))
            assert all(map(isfinite, a))
            if key == "MASS":
                i = len(mass) + 1
                assert a[:2] == [number + 1, i] and len(a) == 60
                m = a[2:]
                assert all(x >= 0 for x in m[:55])
                if i in previous:
                    assert m[:15] == previous[i][1]
                previous[i] = water[i - 1][1], m[15:30]
                mass.append(m)
                if i == count:
                    assert len(flow) == len(water) == count
                    assert exits is not None
                    yield current, flow, water, mass, exits, number + 1
                    exits = None
                    flow, water, mass = [], [], []
                    number += 1
            else:
                d = start + timedelta(days=number)
                current = d.year, d.timetuple().tm_yday
                assert tuple(a[:2]) == current
                if key == "FLOW":
                    assert min(a[3:8] + a[9:]) >= 0
                if key == "EXIT":
                    assert exits is None
                    exits = a[2:]
                else:
                    target = flow if key == "FLOW" else water
                    i = len(target) + 1
                    assert a[2] == i
                    if key == "WATER" and i in previous:
                        assert previous[i][0] == a[3]
                    target.append(a[3:])
    assert finished and number == (date(first + years, 1, 1) - start).days


STRIP = str.maketrans("[],", "   ")


def balances(group):
    # A row holds opening stock, closing stock, supply, outward flux and bound.
    rows = [[] for _ in range(7)]
    bed_max = link_max = 0.0
    for _, flow, water, mass, exits, day_number in group:
        a, b, r, l = map(fsum, zip(*water))
        rows[0].append(
            (
                a,
                b,
                r,
                l + fsum(exits),
                gamma(24 * (8 + 12) + 12, 2**-24) * (a + b + abs(r) + abs(l)),
            )
        )
        updates = sum((f[6] + 1) * m[-1] for f, m in zip(flow, mass))
        # Sixteen rounded operations per strip/source as in Budget::check.
        # Allow all possible source-day keys through this simulation day.
        g = gamma(16 * updates * len(mass) * day_number, 2**-53)
        for k in range(5):

            def stock(j, k=k, mass=mass):
                return fsum(v for m in mass for v in (m[j + k], m[j + k + 5]))

            opening, closing = stock(0), stock(15)
            gen = stock(30)
            dep = fsum(m[40 + k] for m in mass)
            export = mass[-1][45 + k]
            rows[k + 1].append(
                (
                    opening,
                    closing,
                    gen,
                    dep + export,
                    g * (opening + closing + gen + dep + export),
                )
            )
            for i, m in enumerate(mass):
                bed = fsum([m[25 + k], -m[10 + k], -m[40 + k]])
                assert abs(bed) <= g * (m[25 + k] + m[10 + k] + m[40 + k])
                bed_max = max(bed_max, abs(bed))
                donor = mass[i - 1][45 + k] if i else 0.0
                link = fsum([donor, m[5 + k], -m[20 + k], -m[50 + k]])
                assert abs(link) <= g * (donor + m[5 + k] + m[20 + k] + m[50 + k])
                link_max = max(link_max, abs(link))
    rows[6] = [tuple(map(fsum, zip(*items))) for items in zip(*rows[1:6])]
    for k, items in enumerate(rows):
        a, b = items[0][0], items[-1][1]
        r, l, bound = [fsum(x) for x in list(zip(*items))[2:]]
        scale = max(r, l, abs(b - a))
        residual = fsum([r, -l, a, -b])
        assert abs(residual) <= bound, (group[0][0], k, residual, bound)
        yield (
            k,
            (
                residual,
                scale,
                abs(residual) / scale if scale else None,
                bound,
                bed_max,
                link_max,
            ),
        )


def stamp(day):
    return f"{day[0][0]:04d}/{day[0][1]:03d}"


def windows(idx, mode, history, output):
    dates = [day[0] for day in history]
    groups = [history[i : i + 7] for i in range(0, len(history), 7)]
    focal = [history[dates.index(t) - 1 : dates.index(t) + 7] for t in FOCUS[idx]]
    labels = ["water_m3", "c1", "c2", "c3", "c4", "c5", "sediment_kg"]
    results = [dict(balances(g)) for g in groups]
    for k, label in enumerate(labels):
        all_k = [item[k] for item in results]
        worst = max(range(len(groups)), key=lambda j: all_k[j][2] or 0)
        misses = sum((v[2] or 0) > GOAL for v in all_k)
        limited = sum(v[1] > 0 and v[3] > GOAL * v[1] for v in all_k)
        drift = fsum(v[0] for v in all_k)
        output.writerow(
            [
                idx,
                mode,
                "worst_week",
                stamp(groups[worst][0]),
                stamp(groups[worst][-1]),
                label,
                *all_k[worst],
                len(groups),
                misses,
                limited,
                drift,
            ]
        )
    for group in [*focal, history]:
        for k, data in balances(group):
            output.writerow(
                [
                    idx,
                    mode,
                    "union" if group is history else "focus",
                    stamp(group[0]),
                    stamp(group[-1]),
                    labels[k],
                    *data,
                    "",
                    "",
                    "",
                    "",
                ]
            )


def measures(f, m):
    hours = f[8:32]
    return [
        fsum(hours),
        f[1],
        f[2],
        f[3],
        f[4],
        f[32],
        max(hours),
        fsum(m[30:40]),
        fsum(m[40:45]),
        fsum(m[45:50]),
        *m[45:50],
    ]


FIELDS = [
    "out_m3",
    "entry_m3",
    "mobile_m3",
    "retained_m3",
    "transit_m3",
    "return_m3",
    "peak_m3_h",
    "det_kg",
    "dep_kg",
    "export_kg",
    "c1_kg",
    "c2_kg",
    "c3_kg",
    "c4_kg",
    "c5_kg",
]


def predictions(idx, mode, original, history, events, differences):
    worst = {}
    totals = []
    switches = [0] * 3
    for left, right in zip(original, history, strict=True):
        assert left[0] == right[0]
        for i, (a, b, m, n) in enumerate(
            zip(left[1], right[1], left[3], right[3], strict=True), 1
        ):
            values = measures(a, m), measures(b, n)
            for key, (x, y) in zip(FIELDS, zip(*values)):
                if key not in worst or abs(y - x) > worst[key][0]:
                    worst[key] = abs(y - x), i, stamp(right), x, y
            for j, (x, y) in enumerate(
                [
                    (m[55] > m[56], n[55] > n[56]),
                    (values[0][7] > 0, values[1][7] > 0),
                    (values[0][0] > 0, values[1][0] > 0),
                ]
            ):
                switches[j] += x != y
            if left[0] in FOCUS[idx]:
                h = b[8:32]
                events.writerow(
                    [
                        idx,
                        mode,
                        stamp(right),
                        i,
                        int(n[-1]),
                        b[5],
                        h.index(max(h)) + 1 if max(h) else 0,
                        n[55],
                        n[56],
                        fsum(abs(x - y) for x, y in zip(a[8:32], h)),
                        *values[1],
                    ]
                )
        totals.append(values)
    for j, key in enumerate(FIELDS):
        differences.writerow(
            [
                idx,
                mode,
                key,
                *worst[key],
                *(fsum(v[i][j] for v in totals) for i in (0, 1)),
                *switches,
            ]
        )


def main():
    work, dest = map(Path, sys.argv[1:3])
    dest.mkdir(exist_ok=True)
    streams = []

    def writer(name, fields):
        stream = (dest / (name + ".csv")).open("w")
        streams.append(stream)
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(fields.split())
        return w

    budget = writer(
        "budgets",
        "id mode window first last volume residual scale relative bound max_bed_kg max_link_kg weeks misses limited drift",
    )
    events = writer(
        "events",
        "id mode date ofe cells arrival_s peak_hour shear_Pa critical_Pa hourly_L1_m3 "
        + " ".join(FIELDS),
    )
    diffs = writer(
        "differences",
        "id mode field max_abs ofe date reference candidate terminal_sum_ref terminal_sum_candidate shear_switches det_switches wet_switches",
    )
    for idx in (*DEVELOPMENT, *CHALLENGE):
        challenge = idx in CHALLENGE
        specs = [("reference" if challenge else "profile", "frozen")]
        specs += [
            ("stress" if challenge else "detail", f"observed-{n}")
            for n in ([20] if challenge else [20, 10, 5, 2, 1])
        ]
        for folder, mode in specs:
            path = work / folder / str(idx) / "1" / mode / "log"
            history = list(days(path, idx))
            if mode == "frozen":
                original = history
            windows(idx, mode, history, budget)
            predictions(idx, mode, original, history, events, diffs)
            print(idx, mode, flush=True)
    for stream in streams:
        stream.close()


if __name__ == "__main__":
    main()
