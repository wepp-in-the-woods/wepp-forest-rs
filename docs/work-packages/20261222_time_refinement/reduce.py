"""Read completed scratch runs. Write deterministic summaries of the three clocks."""

import csv
import io
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from contextlib import ExitStack
from itertools import pairwise
from math import fsum
from pathlib import Path

HERE = Path(__file__).resolve().parent
SPATIAL = HERE.parent / "20261221_spatial_convergence"
sys.path.insert(0, str(SPATIAL))
import study
from study import CASES, audit, history, signals, windows, writer

# isort: split
# The spatial study installs the W06 and H08 import paths.
from results import checks, work

HEADERS = {
    "steps": "id,divisor,ofe,cells,days,steps,kept,elapsed_s,mean_s,max_s",
    "totals": "id,divisor,focus,first,last,out_m3,entry_m3,return_m3,final_mobile_m3,final_retained_m3,final_transit_m3,peak_m3_h,peak_date,peak_hour,flow_TV_m3_h,export_kg,max_day_kg,max_day,sediment_TV_kg,c1_kg,c2_kg,c3_kg,c4_kg,c5_kg",
    "changes": "id,before,after,focus,hourly_L1_m3,daily_out_L1_m3,entry_L1_m3,return_L1_m3,mobile_L1_m3,retained_L1_m3,transit_L1_m3,sediment_L1_kg,wet_switches,peak_hour_changes",
    "largest": "id,before,after,quantity,date,hour,first,second,delta",
    "peak_changes": "id,before,after,date,h1,h2,peak1_m3_h,peak2_m3_h,gap1_m3_h,gap2_m3_h",
}
for name in ("budgets", "misses", "source", "events", "chemistry"):
    with (SPATIAL / (name + ".csv")).open() as stream:
        HEADERS[name] = next(stream).strip().replace(",mode,", ",divisor,")


def clocks(path, idx, d, cells, days, out):
    stream = (study.numbers(line) for line in signals(path, "CLOCK "))
    counts = [[0, 0, 0.0, 0.0] for _ in cells]
    for date, flows, *_ in days:
        for j, f in enumerate(flows):
            y, day, ofe, n, elapsed, longest = next(stream)
            assert (y, day) == date and ofe == j + 1 and n == f[33]
            assert 0 <= longest <= 60 / d and 0 <= elapsed and bool(n) == bool(longest)
            row = counts[j]
            row[0] += int(n)
            row[1] += int(f[6])
            row[2] += elapsed
            row[3] = max(row[3], longest)
    assert next(stream, None) is None
    for j, (n, kept, elapsed, mx) in enumerate(counts):
        out.writerow(
            [
                idx,
                d,
                j + 1,
                cells[j],
                len(days),
                n,
                kept,
                elapsed,
                elapsed / n if n else "",
                mx,
            ]
        )


def peak(h):
    return h.index(max(h)) + 1 if max(h) else 0


def measures(day):
    # Terminal hourly water includes return. Integrate entry and surface
    # stocks over all OFEs. Avoid counting sediment between OFEs as delivery.
    flows = day[1]
    return (
        flows[-1][8:32],
        fsum(f[1] for f in flows),
        flows[-1][32],
        *(fsum(f[j] for f in flows) for j in (2, 3, 4)),
        day[3][-1][45:50],
    )


def tv(xs):
    return fsum(abs(y - x) for x, y in pairwise(xs))


def summarize(i, d, name, days, previous, out):
    dates = list(map(audit.stamp, days))
    values = list(map(measures, days))
    hrs = [q for v in values for q in v[0]]
    water = [fsum(v[0]) for v in values]
    load = [fsum(v[-1]) for v in values]
    top = hrs.index(max(hrs))
    out["totals"].writerow(
        [
            i,
            d,
            name,
            dates[0],
            dates[-1],
            fsum(hrs),
            fsum(v[1] for v in values),
            fsum(v[2] for v in values),
            *values[-1][3:6],
            max(hrs),
            dates[top // 24] if max(hrs) else "",
            top % 24 + 1 if max(hrs) else 0,
            tv(hrs),
            fsum(load),
            max(load),
            dates[load.index(max(load))] if max(load) else "",
            tv(load),
            *(fsum(v[-1][k] for v in values) for k in range(5)),
        ]
    )
    if not previous:
        return
    assert dates == list(map(audit.stamp, previous))
    prior = list(map(measures, previous))
    key = [i, d // 2, d]
    wet = changed = 0
    for date, x, y in zip(dates, prior, values):
        a, b = x[0], y[0]
        p, q = peak(a), peak(b)
        wet += bool(p) != bool(q)
        if p and q and p != q:
            changed += 1
        if name == "all" and p != q:
            out["peak_changes"].writerow(
                [
                    *key,
                    date,
                    p,
                    q,
                    max(a),
                    max(b),
                    max(a) - sorted(a)[-2],
                    max(b) - sorted(b)[-2],
                ]
            )

    def distance(quantity, a, b):
        diffs = [y - x for x, y in zip(a, b, strict=True)]
        if name == "all":
            k = max(range(len(diffs)), key=lambda j: abs(diffs[j]))
            hourly = quantity == "hour_m3"
            out["largest"].writerow(
                [
                    *key,
                    quantity,
                    dates[k // 24 if hourly else k],
                    k % 24 + 1 if hourly else "",
                    a[k],
                    b[k],
                    diffs[k],
                ]
            )
        return fsum(map(abs, diffs))

    out["changes"].writerow(
        [
            *key,
            name,
            distance("hour_m3", [q for v in prior for q in v[0]], hrs),
            distance("out_m3", [fsum(v[0]) for v in prior], water),
            *(
                distance(field, [v[k] for v in prior], [v[k] for v in values])
                for k, field in enumerate(
                    ("entry_m3", "return_m3", "mobile_m3", "retained_m3", "transit_m3"),
                    1,
                )
            ),
            distance("export_kg", [fsum(v[-1]) for v in prior], load),
            wet,
            changed,
        ]
    )


def quality(folder, i, out):
    with tempfile.TemporaryDirectory() as tmp:
        checks.evidence.work = Path(tmp)
        p = Path(tmp) / str(i)
        p.mkdir()
        (p / "control.wq.csv").symlink_to(folder / "1/budget.csv")
        keys = None
        for d in (1, 2, 4):
            budget = folder / str(d) / "budget.csv"
            with budget.open() as stream:
                current = [
                    tuple(
                        row[k]
                        for k in ("year", "julian_day", "ofe", "species", "operations")
                    )
                    for row in csv.DictReader(stream)
                ]
            if keys is not None:
                assert current == keys
            keys = current
            trial = p / "trial.wq.csv"
            trial.unlink(missing_ok=True)
            trial.symlink_to(budget)
            buf = io.StringIO()
            checks.evidence.chemistry(i, csv.writer(buf))
            for row in csv.reader(buf.getvalue().splitlines()):
                if row[1] == "trial":
                    out.writerow([i, d, *row[2:]])


def reduce(args):
    root, ref, dest, i = args
    folder = root / "runs" / str(i)
    output = dest / str(i)
    output.mkdir()
    with ExitStack() as stack:
        out = {k: writer(stack, output, k + ".csv", v) for k, v in HEADERS.items()}
        discard = csv.writer(io.StringIO())
        previous = None
        for d in (1, 2, 4):
            path = folder / str(d)
            assert len(list(signals(path, "balance="))) == 5
            assert len(list(signals(path, "distributed=upwind target_m=2 "))) == 1
            if d == 1:
                work.compare(ref / "hist" / str(i) / "mesh-2", path)
            cells = study.geometry(path, i, "2", discard)
            rows = list(history(path, i, cells))
            days = [day for day, bound in rows]
            clocks(path, i, d, cells, days, out["steps"])
            windows(i, d, rows, out["budgets"], out["misses"])
            study.sources(path, days, i, d, out["source"], discard)
            audit.predictions(i, d, previous or days, days, out["events"], discard)
            # Preserve prior diagnostic dates without adding new qualification windows.
            for a, b in zip(previous or days, days, strict=True):
                if b[0] not in study.EXTRA.get(i, []):
                    continue
                for j, (f, g, m) in enumerate(zip(a[1], b[1], b[3], strict=True), 1):
                    h = g[8:32]
                    out["events"].writerow(
                        [
                            i,
                            d,
                            audit.stamp(b),
                            j,
                            int(m[-1]),
                            g[5],
                            peak(h),
                            m[55],
                            m[56],
                            fsum(abs(x - y) for x, y in zip(f[8:32], h)),
                            *audit.measures(g, m),
                        ]
                    )
            summarize(i, d, "all", days, previous, out)
            for date in audit.FOCUS[i]:
                k = next(j for j, day in enumerate(days) if day[0] == date)
                span = slice(k - 1, k + 7)
                summarize(
                    i,
                    d,
                    audit.stamp(days[k]),
                    days[span],
                    previous and previous[span],
                    out,
                )
            previous = days
        if i in (1617, 1660):
            quality(folder, i, out["chemistry"])
    print(i, "verified", flush=True)


if __name__ == "__main__":
    assert __debug__
    root, ref, dest = (Path(a).resolve() for a in sys.argv[1:4])
    ids = list(map(int, sys.argv[4:])) or list(CASES)
    dest.mkdir()
    with ProcessPoolExecutor(8) as pool:
        list(pool.map(reduce, [(root, ref, dest, i) for i in ids]))
    for name, header in HEADERS.items():
        file = name + ".csv"
        with (dest / file).open("x") as out:
            out.write(header + "\n")
            for i in ids:
                with (dest / str(i) / file).open() as src:
                    assert next(src).strip() == header
                    out.writelines(src)
