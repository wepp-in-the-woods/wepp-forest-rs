"""Manual Stage 2A.2 audit, from the first source day through the last partial week."""

import sys
from contextlib import ExitStack
from datetime import date
from math import ceil, fsum, isfinite
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261221_hydrology_hardening"))
from results import audit, writer, signals, CASES, DEVELOPMENT, CHALLENGE


def close(x, y, ops):
    assert abs(x - y) <= audit.gamma(ops, 2**-53) * (abs(x) + abs(y)), (x, y, ops)


def postings(path):
    states, sinks = [], []
    with (path / "log").open() as source:
        for line in source:
            if line.startswith(("STATE ", "SINK ")):
                v = list(map(float, line.translate(audit.STRIP).split()[1:]))
                assert all(map(isfinite, v))
                (states if line.startswith("STATE ") else sinks).append(v)
            if line.startswith("EXIT "):
                yield states, sinks
                states, sinks = [], []
    assert not states and not sinks


def climate(path, idx):
    (cli,) = (path / "runs").glob("*.cli")
    for line in cli.read_text().splitlines()[15:]:
        if not line.strip():
            continue
        d, m, y, r, *_ = line.split()
        day = date(int(y), int(m), int(d))
        if day.year >= int(CASES[idx]["first_year"]) + int(CASES[idx]["years"]):
            break
        yield (day.year, day.timetuple().tm_yday), float(r) / 1000


def history(path, idx, cells):
    previous = None
    for row, (states, sinks), (key, precip) in zip(
        audit.days(path / "log", idx), postings(path), climate(path, idx), strict=True
    ):
        day, flow, water, mass, exits, number = row
        n = len(cells)
        assert key == day and len(states) == 2 * n and len(sinks) == n
        assert previous is None or previous == states[:n], day
        previous = states[n:]
        bound = upstream = 0.0
        for i, (f, m, sink) in enumerate(zip(flow, mass, sinks, strict=True)):
            assert cells[i] == m[-1] and f[33] >= f[6]
            area = f[0]
            start, end = states[i], states[i + n]
            assert start[0] == end[0] == area

            def stock(s):
                return fsum([*(v * area for v in s[1:-1]), s[-1]])

            a, b = stock(start), stock(end)
            rain = precip * area
            loss = fsum(sink[:-1]) * area
            for measured, observed in zip((a, b, rain, loss), water[i], strict=True):
                close(measured, observed, len(start) + len(sink))
            water[i] = [a, b, rain, loss]
            outlet = fsum(f[8:32])
            # Bound the wave's net forcing with all available water, including
            # carried stocks and incoming water. Count actual hydraulic steps.
            inventory = a + b + rain + abs(loss)
            bound += (
                audit.gamma(24 * (8 + 12) + 12 + n + len(start), 2**-53) * inventory
            )
            bound += audit.gamma((f[33] + 24) * (cells[i] + 32), 2**-53) * (
                inventory + upstream + outlet + f[1] + f[32]
            )
            upstream = outlet
        close(outlet, exits[0], 26)
        assert exits[1] == sinks[-1][-1]
        yield (day, flow, water, mass, [outlet, sinks[-1][-1]], number), bound


def windows(idx, mode, rows, out, miss):
    names = ["water_m3", "c1", "c2", "c3", "c4", "c5", "sediment_kg"]

    def check(group):
        days, bounds = zip(*group)
        # Reuse only the sediment bounds. The original water bound is f32.
        values = dict(audit.balances(days))
        residual, scale, relative, _, bed, link = values[0]
        bound = fsum(bounds)
        assert abs(residual) <= bound, (idx, mode, days[0][0], residual, bound)
        values[0] = residual, scale, relative, bound, bed, link
        return values

    def report(group, kind):
        first, last = (audit.stamp(group[j][0]) for j in (0, -1))
        for k, v in check(group).items():
            row = [idx, mode, kind, first, last, names[k], *v]
            if (v[2] or 0) > audit.GOAL:
                miss.writerow(row)
            yield row

    for row in rows:
        check([row])
    weeks = [list(report(rows[i : i + 7], "week")) for i in range(0, len(rows), 7)]
    for column in zip(*weeks):
        worst = max(column, key=lambda r: r[8] or 0)
        worst[2] = "worst_week"
        out.writerow(
            [
                *worst,
                len(weeks),
                sum((r[8] or 0) > audit.GOAL for r in column),
                sum(0 < r[7] * audit.GOAL < r[9] for r in column),
                fsum(r[6] for r in column),
                sum(r[7] == 0 for r in column),
            ]
        )
    dates = [d[0] for d, b in rows]
    for t in audit.FOCUS[idx]:
        i = dates.index(t)
        group = rows[i - 1 : i + 7]
        assert len(group) == 8
        for r in report(group, "focus"):
            out.writerow([*r, "", "", "", "", ""])
    for r in report(rows, "union"):
        out.writerow([*r, "", "", "", "", ""])


def changes(idx, label, left, right, switches, timing, clocks):
    peaks = arrivals = wet = 0
    worst = None
    for a, b in zip(left, right, strict=True):
        for i, (x, y, m, n) in enumerate(zip(a[1], b[1], a[3], b[3], strict=True), 1):

            def peak(f):
                h = f[8:32]
                return h.index(max(h)) + 1 if max(h) else 0

            p, q = peak(x), peak(y)
            if p != q or a[0] in audit.FOCUS[idx]:
                clocks.writerow(
                    [
                        idx,
                        label,
                        audit.stamp(b),
                        i,
                        int(a[0] in audit.FOCUS[idx]),
                        x[5],
                        y[5],
                        p,
                        q,
                        max(x[8:32]),
                        max(y[8:32]),
                    ]
                )
            peaks += p != q
            arrivals += x[5] != y[5]
            wet += bool(p) != bool(q)
            det, now = fsum(m[30:40]), fsum(n[30:40])
            if (
                (m[55] > m[56]) != (n[55] > n[56])
                or (det > 0) != (now > 0)
                or bool(p) != bool(q)
            ):
                switches.writerow(
                    [
                        idx,
                        label,
                        audit.stamp(b),
                        i,
                        m[55],
                        n[55],
                        m[56],
                        n[56],
                        det,
                        now,
                        fsum(x[8:32]),
                        fsum(y[8:32]),
                    ]
                )
            if worst is None or abs(m[55] - n[55]) > worst[0]:
                worst = (abs(m[55] - n[55]), audit.stamp(b), i, m[55], n[55])
    timing.writerow([idx, label, peaks, arrivals, wet, *worst])


def reduce(root, dest, ids):
    dest.mkdir(exist_ok=True)
    with ExitStack() as stack:

        def output(name, fields=None):
            return writer(stack, dest, name + ".csv", fields)

        budgets = output(
            "budgets",
            "id,mode,window,first,last,volume,residual,scale,relative,bound,max_bed_kg,max_link_kg,weeks,misses,limited,drift,zero_weeks",
        )
        events, diffs = map(output, ("events", "differences"))
        grid = output("grid", "id,target_m,ofe,length_m,cells,actual_m")
        absolute = output(
            "absolute",
            "id,mode,balance,days,drift_m3,max_signed_m3,bound_m3,year,julian,ofe",
        )
        switches = output(
            "switches",
            "id,mode,date,ofe,shear_ref_Pa,shear_Pa,critical_ref_Pa,critical_Pa,det_ref_kg,det_kg,out_ref_m3,out_m3",
        )
        clocks = output(
            "clocks",
            "id,mode,date,ofe,focal,arrival_before_s,arrival_after_s,peak_before_h,peak_after_h,peak_before_m3_h,peak_after_m3_h",
        )
        timing = output(
            "timing",
            "id,mode,peak_hour_changes,arrival_changes,wet_changes,max_shear_delta_Pa,date,ofe,before_Pa,after_Pa",
        )
        misses = output(
            "misses",
            "id,mode,window,first,last,volume,residual,scale,relative,bound,max_bed_kg,max_link_kg",
        )
        for idx in ids:
            for dx in [0, 20, 5]:
                label = f"{dx}m" if dx else "fixed"
                suffix = f"-{dx}" if dx else ""
                folder = root / "hist" / str(idx)
                path = folder / ("audited" + suffix)
                old = folder / ("prior" + suffix)
                lines = list(signals(path, "balance="))
                assert len(lines) == 5
                for line in lines:
                    metrics, day = line.strip().split(" at=")
                    absolute.writerow(
                        [
                            idx,
                            label,
                            *(v.split("=")[1] for v in metrics.split()),
                            *map(int, day.strip("()").split(",")),
                        ]
                    )
                cells = []
                for line in signals(path, "GRID "):
                    _, i, length, n = line.split()
                    n = int(n)
                    assert int(i) == len(cells) + 1 and n == (
                        ceil(float(length) / dx) if dx else 32
                    )
                    cells.append(n)
                    grid.writerow([idx, label, i, length, n, float(length) / n])
                assert len(cells) == int(CASES[idx]["ofes"])
                left = list(audit.days(old / "log", idx))
                assert all([m[-1] for m in d[3]] == cells for d in left)
                rows = list(history(path, idx, cells))
                right = [d for d, b in rows]
                windows(idx, label, rows, budgets, misses)
                audit.predictions(idx, label, left, right, events, diffs)
                changes(idx, label, left, right, switches, timing, clocks)
                print(idx, label, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Use assertions")
    reduce(
        Path(sys.argv[1]),
        Path(sys.argv[2]),
        list(map(int, sys.argv[3:])) or [*DEVELOPMENT, *CHALLENGE],
    )
