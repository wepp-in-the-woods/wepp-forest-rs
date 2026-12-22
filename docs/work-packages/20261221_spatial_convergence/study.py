"""Reduce complete day-one runs in parallel by deck. W06 owns the budget math."""

import sys
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from itertools import pairwise
from math import ceil, fsum, ulp
from pathlib import Path

HERE = Path(__file__).resolve().parent
W = HERE.parent / "20261221_conservative_water_state"
sys.path.insert(0, str(W))
from balances import CASES, audit, changes, history, signals, windows, writer

EXTRA = {1: [(4, 6)], 1143: [(2022, 129)], 1617: [(2001, 348)], 1660: [(2001, 348)]}
# Explanatory traces selected after the screen. No change to windows.
EXTRA[1641] = [(4, 233), (8, 228)]
EXTRA[1143].append((2021, 3))
EXTRA[485] = [(2001, 338)]
NEST = (925, 1617, 1660, 485, 1143)


def modes(i):
    yield from ("fixed", "20", "10", "5", "2", "1", "profile")
    if i in NEST:
        yield from ("n8", "n16")
        if i != 485:
            yield "n64"


def suffix(m):
    return "" if m == "fixed" else "-" + m


def profiles(path):
    (slp,) = (path / "runs").glob("*.slp")
    lines = iter(
        l for l in slp.read_text().splitlines() if l.strip() and not l.startswith("#")
    )
    next(lines)
    count = int(next(lines))
    width = float(next(lines).split()[1])
    for _ in range(count):
        n, length = next(lines).split()
        data = list(map(float, next(lines).replace(",", " ").split()))
        assert len(data) == 2 * int(n) and data[0] == 0
        yield float(length), width, data[::2], data[1::2]


def numbers(line):
    return list(map(float, line.translate(audit.STRIP).split()[1:]))


def geometry(path, i, m, out):
    cells = []
    for j, (profile, grid, samples) in enumerate(
        zip(
            profiles(path),
            signals(path, "GRID "),
            signals(path, "PROFILE_SLOPES "),
            strict=True,
        ),
        1,
    ):
        length, width, x, s = profile
        ofe, l, n = numbers(grid)
        n = int(n)
        k, *actual = numbers(samples)
        assert ofe == k == j and l == length and n == len(actual)
        spans = [b - a for a, b in pairwise(x)]
        if m == "profile":
            expected = max(ceil(l / 2), ceil(x[-1] / min(spans)))
        elif m.isdigit():
            expected = ceil(l / int(m))
        else:
            expected = 32 if m == "fixed" else int(m[1:])
        assert n == expected
        grade = fsum(d * (a + b) / 2 for d, a, b in zip(spans, s, s[1:])) / x[-1]
        # Independent barycentric interpolation in physical metres.
        pos = [t * l / x[-1] for t in x]
        errors = []
        visited = set()
        for t, v in enumerate(actual):
            center = (2 * t + 1) * l / (2 * n)
            b = next(b for b, z in enumerate(pos) if z >= center)
            visited.add(b)
            left, right = pos[b - 1 : b + 1]
            predicted = ((right - center) * s[b - 1] + (center - left) * s[b]) / (
                right - left
            )
            errors.append(abs(predicted - v))
            assert errors[-1] <= audit.gamma(16, 2**-53) * max(s) * l / (right - left)
        if m == "profile":
            assert len(visited) == len(spans)
        out.writerow(
            [
                i,
                m,
                j,
                l,
                width,
                n,
                l / n,
                min(spans) * l / x[-1],
                grade,
                len(spans) - len(visited),
                max(errors),
            ]
        )
        cells.append(n)
    assert len(cells) == int(CASES[i]["ofes"])
    return cells


def sources(path, days, i, m, out, detail):
    # Reconcile each class separately for each source OFE and generation
    # day, including packets crossing midnight on the receiving link.
    stream = (numbers(l) for l in signals(path, "SOURCE "))
    line = next(stream, None)
    prior = {}
    max_local = max_link = 0.0
    keys = 0
    for day in days:
        date, flows, _, mass, _, serial = day
        donor = {}
        for j, (f, a) in enumerate(zip(flows, mass), 1):
            loads = [{} for _ in range(6)]
            while line and line[:2] == [serial, j]:
                _, _, kind, g, d, *kg = line
                key = int(g), int(d)
                assert (
                    1 <= g <= j and 1 <= d <= serial and len(kg) == 5 and min(kg) >= 0
                )
                table = loads[int(kind)]
                assert key not in table
                table[key] = kg
                if i in (1617, 1660) and date == (2001, 348) and j == 3:
                    detail.writerow([i, m, audit.stamp(day), j, int(kind), *key, *kg])
                line = next(stream, None)
            opening, _, _, export, closing, pending = loads
            prev, transit = prior.get(j, ({}, {}))
            assert opening == prev
            prior[j] = closing, pending
            # Same conservative daily count as A05, plus underflow per operation.
            ops = 16 * (f[6] + 1) * a[-1] * len(mass) * serial
            gamma = audit.gamma(ops, 2**-53)
            for key in sorted(set().union(donor, transit, *loads, {(j, serial)})):
                gen = (
                    [x + y for x, y in zip(a[30:35], a[35:40])]
                    if key == (j, serial)
                    else [0.0] * 5
                )
                for x in zip(
                    gen, *(t.get(key, [0.0] * 5) for t in [*loads, donor, transit])
                ):
                    g, o, r, b, e, c, p, u, t = x
                    local = abs(fsum([g, o, r, -b, -e, -c]))
                    link = abs(fsum([u, t, -r, -p]))
                    assert local <= gamma * (g + o + r + b + e + c) + ops * ulp(0.0), (
                        i,
                        m,
                        serial,
                        j,
                        key,
                        x,
                    )
                    assert link <= gamma * (u + t + r + p) + ops * ulp(0.0), (
                        i,
                        m,
                        serial,
                        j,
                        key,
                        x,
                    )
                    max_local = max(max_local, local)
                    max_link = max(max_link, link)
                keys += 1
            donor = export
    assert line is None
    out.writerow([i, m, keys, max_local, max_link])


def details(path, days, i, m, out):
    spatial = (numbers(l) for l in signals(path, "SPATIAL "))
    peaks = (numbers(l) for l in signals(path, "MAXIMUM "))
    planes = list(profiles(path))
    totals = [[0.0] * 5 for _ in planes]
    for day in days:
        date, flow, _, mass, _, serial = day
        for j, (f, a, (length, width, x, s)) in enumerate(
            zip(flow, mass, planes, strict=True), 1
        ):
            year, d, ofe, *v = next(spatial)
            num, k, strip, *peak = next(peaks)
            assert (year, d) == date and k == j == ofe and num == serial
            assert bool(strip) == bool(a[55]) and 0 <= strip <= a[-1]
            grade = (
                fsum((b - a) * (u + w) / 2 for a, b, u, w in zip(x, x[1:], s, s[1:]))
                / x[-1]
            )
            assert abs(v[16] - grade) <= audit.gamma(6 * len(s) + 3, 2**-24) * max(s)
            assert (
                v[17] == length
                and abs(f[0] - length * width) <= audit.gamma(3, 2**-24) * f[0]
            )
            for t, z in enumerate([f[33], f[6], *v[:3]]):
                totals[j - 1][t] += z
            if date in audit.FOCUS[i] + EXTRA.get(i, []):
                out["contact"].writerow(
                    [
                        i,
                        m,
                        audit.stamp(day),
                        j,
                        serial,
                        int(strip),
                        (strip - 0.5) * length / a[-1] if strip else "",
                        *peak,
                        *v[:16],
                        *v[19:],
                        fsum(a[30:35]),
                        fsum(a[35:40]),
                        fsum(a[50:55]),
                        *f[8:32],
                    ]
                )
    assert next(spatial, None) is next(peaks, None) is None
    for j, (steps, records, cfl, splits, elapsed) in enumerate(totals, 1):
        out["work"].writerow(
            [
                i,
                m,
                j,
                int(steps),
                int(records),
                int(cfl),
                int(splits),
                elapsed / steps if steps else "",
            ]
        )


def switches(i, m, ref, days, out):
    changed = []
    margins = []
    for left, right in zip(ref, days, strict=True):
        for j, (a, b, x, y) in enumerate(zip(left[1], right[1], left[3], right[3]), 1):
            h, k = a[8:32], b[8:32]
            p, q = [r.index(max(r)) + 1 if max(r) else 0 for r in (h, k)]
            if p != q or right[0] in audit.FOCUS[i] + EXTRA.get(i, []):
                gaps = [max(r) - sorted(r)[-2] for r in (h, k)]
                focal = right[0] in audit.FOCUS[i]
                out["margins"].writerow(
                    [
                        i,
                        m,
                        audit.stamp(right),
                        j,
                        int(focal),
                        p,
                        q,
                        max(h),
                        max(k),
                        *gaps,
                    ]
                )
                if p != q:
                    margins.append([int(focal), int(0 in gaps and p * q > 0)])
            det, now = fsum(x[30:40]), fsum(y[30:40])
            if bool(det) != bool(now):
                changed.append((det, now, fsum(x[45:50]), fsum(y[45:50])))
    out["onset"].writerow(
        [
            i,
            m,
            len(changed),
            *[fsum(x[j] for x in changed) for j in range(4)],
            len(margins),
            sum(x[0] for x in margins),
            sum(x[1] for x in margins),
        ]
    )


def successive(i, before, left, after, right, out):
    # Integrated over the same OFE. Max shear is an extremum over that reach.
    for j in range(len(left[0][1])):

        def values(rows, j=j):
            return [(r[1][j], r[3][j]) for r in rows]

        a, b = values(left), values(right)

        def totals(pairs):
            return [
                fsum(audit.measures(f, v)[k] for f, v in pairs) for k in (0, 1, 7, 8, 9)
            ]

        delta = [y - x for x, y in zip(totals(a), totals(b))]
        wet = tau = det = peak = 0
        shape = 0.0
        for day, (f, x), (g, y) in zip(left, a, b, strict=True):
            h, k = f[8:32], g[8:32]
            wet += bool(max(h)) != bool(max(k))
            tau += (x[55] > x[56]) != (y[55] > y[56])
            det += bool(fsum(x[30:40])) != bool(fsum(y[30:40]))
            if day[0] in audit.FOCUS[i]:
                peak += (h.index(max(h)) if max(h) else -1) != (
                    k.index(max(k)) if max(k) else -1
                )
            shape += fsum(abs(u - v) for u, v in zip(h, k))
        out.writerow(
            [
                i,
                before,
                after,
                j + 1,
                int(a[0][1][-1]),
                int(b[0][1][-1]),
                *delta,
                shape,
                wet,
                tau,
                det,
                peak,
            ]
        )


HEADERS = {
    "successive": "id,before,after,ofe,n_before,n_after,out_delta_m3,entry_delta_m3,det_delta_kg,dep_delta_kg,export_delta_kg,hourly_L1_m3,wet,shear,onset,focal_peak",
    "grid": "id,mode,ofe,length_m,width_m,cells,dx_m,shortest_m,mean_grade,unsampled_segments,max_slope_error",
    "source": "id,mode,ofe_day_keys,max_local_kg,max_link_kg",
    "origins": "id,mode,date,ofe,kind,origin_ofe,origin_day,c1_kg,c2_kg,c3_kg,c4_kg,c5_kg",
    "contact": "id,mode,date,ofe,day,strip,center_m,end_s,dt_s,slope,Q_m3_s,rill_m3_s,wetted_m2,depth_m,cfl,splits,elapsed_s,liquid_m,carry_m,plant_m,residue_m,net_m,opening_mobile_m,opening_retained_m,soil_m,ice_m,ks_m_s,winter,intake_m3,tile_m3,received_return_m3,front_m,interrill_kg,rill_kg,accepted_kg,"
    + ",".join(f"h{h}_m3" for h in range(1, 25)),
    "work": "id,mode,ofe,steps,records,cfl,splits,mean_dt_s",
    "margins": "id,mode,date,ofe,focal,ref_h,h,ref_m3_h,peak_m3_h,ref_gap_m3_h,gap_m3_h",
    "onset": "id,mode,changes,det_ref_kg,det_kg,export_ref_kg,export_kg,peak_changes,focal_changes,exact_ties",
}
for name in [
    "budgets",
    "misses",
    "absolute",
    "events",
    "differences",
    "switches",
    "timing",
    "clocks",
]:
    with (W / (name + ".csv")).open() as f:
        HEADERS[name] = next(f).strip()


def reduce(args):
    root, dest, i = args
    folder = root / "hist" / str(i)
    dest.mkdir(parents=True)
    with ExitStack() as stack:
        out = {k: writer(stack, dest, k + ".csv", h) for k, h in HEADERS.items()}
        for m in modes(i):
            path = folder / ("probe" + suffix(m))
            cells = geometry(path, i, m, out["grid"])
            rows = list(history(path, i, cells))
            days = [row for row, bound in rows]
            if m == "fixed":
                ref = days
            if m in ("20", "10", "5", "2", "1", "n8", "n16", "n64"):
                if m in ("20", "n8"):
                    previous = None
                if m == "n64":
                    previous = ("fixed", ref)
                if previous:
                    successive(i, *previous, m, days, out["successive"])
                if m == "n16":
                    successive(i, m, days, "fixed", ref, out["successive"])
                previous = (m, days)
            local = list(signals(path, "balance="))
            assert len(local) == 5
            for line in local:
                metrics, at = line.strip().split(" at=")
                out["absolute"].writerow(
                    [
                        i,
                        m,
                        *(v.split("=")[1] for v in metrics.split()),
                        *map(int, at.strip("()").split(",")),
                    ]
                )
            windows(i, m, rows, out["budgets"], out["misses"])
            details(path, days, i, m, out)
            sources(path, days, i, m, out["source"], out["origins"])
            audit.predictions(i, m, ref, days, out["events"], out["differences"])
            changes(i, m, ref, days, out["switches"], out["timing"], out["clocks"])
            switches(i, m, ref, days, out)
            for day, original in zip(days, ref, strict=True):
                if day[0] in EXTRA.get(i, []):
                    for j, (f, a, b) in enumerate(zip(day[1], day[3], original[1]), 1):
                        h = f[8:32]
                        out["events"].writerow(
                            [
                                i,
                                m,
                                audit.stamp(day),
                                j,
                                int(a[-1]),
                                f[5],
                                h.index(max(h)) + 1 if max(h) else 0,
                                a[55],
                                a[56],
                                fsum(abs(x - y) for x, y in zip(h, b[8:32])),
                                *audit.measures(f, a),
                            ]
                        )
            print(i, m, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    root, dest = map(Path, sys.argv[1:3])
    ids = list(map(int, sys.argv[3:])) or list(CASES)
    with ProcessPoolExecutor(8) as pool:
        list(pool.map(reduce, [(root, dest / str(i), i) for i in ids]))
    for name in HEADERS:
        with (dest / (name + ".csv")).open("x") as f:
            for j, i in enumerate(ids):
                with (dest / str(i) / (name + ".csv")).open() as src:
                    if j:
                        next(src)
                    f.writelines(src)
    assert len((dest / "misses.csv").read_text().splitlines()) == 1
