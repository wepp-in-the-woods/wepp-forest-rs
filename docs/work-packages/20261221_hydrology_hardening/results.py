"""Manual bounded reduction. Run with assertions enabled on a completed study."""

import csv
import io
import math
import sys
import tempfile
from contextlib import ExitStack
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
A05 = HERE.parent / "20261221_hydrology_architecture"
sys.path.insert(0, str(A05))
import audit
import checks
import work
from plan import DEVELOPMENT, CHALLENGE
from bench import CASES

SCORED = [
    ("parent", "fixed"),
    ("parent-20", "candidate-20"),
    ("parent-5", "candidate-5"),
]


def writer(stack, dest, name, header=None):
    if header is None:
        with (A05 / name).open() as f:
            header = next(f).strip()
    out = stack.enter_context((dest / name).open("w"))
    out.write(header + "\n")
    return csv.writer(out, lineterminator="\n")


def folder(root, series, idx, mode, rep=1):
    return root / series / str(idx) / str(rep) / mode


def same_daily(a, b):
    for name in ("out", "budget.csv"):
        p, q = a / name, b / name
        assert p.exists() == q.exists(), (p, q)
        if p.exists():
            assert p.read_bytes() == q.read_bytes(), (p, q)


def products(root):
    for idx in DEVELOPMENT:
        for dx in (20, 5):
            work.compare(
                folder(root, "structural", idx, f"structure-{dx}"),
                folder(root, "base", idx, f"parent-{dx}"),
            )
        daily = folder(root, "daily", idx, "plain")
        same_daily(folder(root, "before", idx, "control"), daily)
        for old, new in SCORED:
            work.compare(
                folder(root, "final", idx, new),
                folder(
                    root,
                    "detail",
                    idx,
                    new.replace("candidate", "audited").replace("fixed", "audited"),
                ),
            )
            same_daily(
                folder(root, "before", idx, old), folder(root, "daily", idx, new)
            )
            for rep in range(1, 4):
                a, b = [folder(root, "final", idx, m, rep) for m in (old, new)]
                work.compare(a, b)
                work.compare(folder(root, "final", idx, new), b)
        for rep in range(1, 4):
            work.compare(
                folder(root, "compat", idx, "plain"),
                folder(root, "final", idx, "plain", rep),
            )
        for series, old, new in [
            ("buffers", "structure-20", "reuse-20"),
            ("storage", "reuse-20", "flat-20"),
            ("scheduling", "flat-20", "skip-20"),
        ]:
            for rep in range(1, 4):
                work.compare(
                    folder(root, series, idx, old, rep),
                    folder(root, series, idx, new, rep),
                )


def signals(path, prefix):
    with (path / "log").open() as f:
        yield from (line for line in f if line.startswith(prefix))


def physical(a, b):
    # The audit bound counts actual advances. Skipping a no-op can tighten it.
    def rows(path):
        for row in checks.physical(path / "log"):
            if isinstance(row, str) and row.startswith("balance="):
                yield [v for v in row.split() if not v.startswith("bound_m3=")]
            else:
                yield row

    for x, y in zip(rows(a), rows(b), strict=True):
        assert x == y, (a, b, x, y)


def history(root, idx, dx, grid, activity, absolute):
    challenge = idx in CHALLENGE
    suffix = f"-{dx}" if dx else ""
    series = (
        ("original" if not dx else "challenge")
        if challenge
        else ("detail" if dx in (0, 20, 5) else "refine")
    )
    path = folder(root, series, idx, "audited" + suffix)
    days = list(audit.days(path / "log", idx))
    lines = list(signals(path, "balance="))
    assert len(lines) == 5
    for line in lines:
        metrics, date = line.strip().split(" at=")
        absolute.writerow(
            [
                idx,
                dx or "fixed",
                *(field.split("=")[1] for field in metrics.split()),
                *map(int, date.strip("()").split(",")),
            ]
        )
    cells = []
    for line in signals(path, "GRID "):
        _, i, length, n = line.split()
        n = int(n)
        assert int(i) == len(cells) + 1 and n == (
            math.ceil(float(length) / dx) if dx else 32
        )
        cells.append(n)
        grid.writerow([idx, dx or "fixed", i, length, n, float(length) / n])
    assert len(cells) == int(CASES[idx]["ofes"])
    assert all([m[-1] for m in d[3]] == cells for d in days)
    # Reconstruct daily absolute balances too, including zero scales.
    for d in days:
        list(audit.balances([d]))
    if dx in (0, 20, 5):
        old = folder(
            root,
            ("stress" if dx else "fixedstress")
            if challenge
            else ("profile" if dx else "parentfixed"),
            idx,
            "prior" + suffix,
        )
        physical(old, path)
        if challenge:
            same_daily(old, path)
        if dx:
            pre = folder(
                root, "oldstress" if challenge else "preschedule", idx, "pre" + suffix
            )
            for m in (pre, path):
                (row,) = signals(m, "ACTIVITY ")
                writer_ns, intervals, steps, dry, still, static, intercepted, empty = (
                    map(int, row.translate(audit.STRIP).split()[1:])
                )
                (profile,) = signals(m, "PROFILE ")
                data = list(map(int, profile.translate(audit.STRIP).split()[1:]))
                activity.writerow(
                    [
                        idx,
                        m.name,
                        intervals,
                        steps,
                        intervals - steps + data[7],
                        dry,
                        still,
                        static,
                        intercepted,
                        empty,
                        *data[7:10],
                        data[-1],
                        writer_ns / 1e9,
                        (data[5] - writer_ns) / 1e9,
                        data[6] / 1e9,
                    ]
                )
            hashes = list(signals(pre, "HISTORY "))
            assert len(hashes) == len(days) * len(cells) and hashes == list(
                signals(path, "HISTORY ")
            ), (pre, path)
            physical(pre, path)
            if challenge:
                same_daily(pre, path)
            else:
                work.compare(pre, path)
    return days


def budgets(root, dest):
    with ExitStack() as stack:
        budgets, events, diffs = [
            writer(stack, dest, name + ".csv")
            for name in ("budgets", "events", "differences")
        ]
        grid = writer(
            stack, dest, "grid.csv", "id,target_m,ofe,length_m,cells,actual_m"
        )
        activity = writer(
            stack,
            dest,
            "activity.csv",
            "id,mode,intervals,advances,idle,dry_advances,dry_no_mobile,dry_static,intercepted,intercepted_empty,cfl,splits,saved,allocations,ledger_s,other_wq_s,report_s",
        )
        switches = writer(
            stack,
            dest,
            "switches.csv",
            "id,mode,date,ofe,shear_ref_Pa,shear_Pa,critical_ref_Pa,critical_Pa,det_ref_kg,det_kg",
        )
        absolute = writer(
            stack,
            dest,
            "absolute.csv",
            "id,mode,balance,days,drift_m3,max_signed_m3,bound_m3,year,julian,ofe",
        )
        for idx in (*DEVELOPMENT, *CHALLENGE):
            challenge = idx in CHALLENGE
            frozen = folder(
                root, "reference" if challenge else "profile", idx, "frozen"
            )
            reference = list(audit.days(frozen / "log", idx))
            audit.windows(idx, "frozen", reference, budgets)
            for dx in [0, 20, 5] if challenge else [0, 20, 5, 10, 2, 1]:
                rows = history(root, idx, dx, grid, activity, absolute)
                label = f"{dx}m" if dx else "fixed"
                audit.windows(idx, label, rows, budgets)
                audit.predictions(idx, label, reference, rows, events, diffs)
                for a, b in zip(reference, rows, strict=True):
                    for i, (x, y) in enumerate(zip(a[3], b[3], strict=True), 1):
                        left, right = math.fsum(x[30:40]), math.fsum(y[30:40])
                        if (x[55] > x[56]) != (y[55] > y[56]) or (left > 0) != (
                            right > 0
                        ):
                            switches.writerow(
                                [
                                    idx,
                                    label,
                                    audit.stamp(b),
                                    i,
                                    x[55],
                                    y[55],
                                    x[56],
                                    y[56],
                                    left,
                                    right,
                                ]
                            )
                print(idx, label, flush=True)


def chemistry(root, dest):
    # Stage 1 kg reconstruction reads a pair of files through its work root.
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as stack:
        out = writer(stack, dest, "chemistry.csv")
        checks.evidence.work = Path(tmp)
        for idx in (1617, 1660):
            p = Path(tmp) / str(idx)
            p.mkdir()
            old = folder(root, "base", idx, "trial") / "budget.csv"
            (p / "control.wq.csv").symlink_to(old)
            for dx in (0, 20, 5, 10, 2, 1):
                suffix = f"-{dx}" if dx else ""
                new = (
                    folder(
                        root,
                        "detail" if dx in (0, 5, 20) else "refine",
                        idx,
                        "audited" + suffix,
                    )
                    / "budget.csv"
                )
                with old.open() as a, new.open() as b:
                    for x, y in zip(csv.DictReader(a), csv.DictReader(b), strict=True):
                        assert all(
                            x[k] == y[k]
                            for k in [
                                "ofe",
                                "year",
                                "julian_day",
                                "species",
                                "operations",
                            ]
                        )
                link = p / "trial.wq.csv"
                link.symlink_to(new)
                buf = io.StringIO()
                checks.evidence.chemistry(idx, csv.writer(buf))
                for row in csv.reader(buf.getvalue().splitlines()):
                    if row[1] == "trial":
                        out.writerow([dx or "fixed", idx, "audited", *row[2:]])
                link.unlink()


def native(root, dest):
    # Compare fresh daily round-trip Q (cumulative-area mm) with native WAT.
    with ExitStack() as stack:
        out = writer(stack, dest, "native.csv")
        for idx in DEVELOPMENT:
            row = CASES[idx]
            first, years, count = (int(row[k]) for k in ("first_year", "years", "ofes"))
            path = next(
                (folder(root, "final", idx, "native") / "output").glob("*.wat.dat")
            )
            with path.open() as stream:
                wat = [
                    line.split()
                    for line in stream
                    if line.strip() and line.split()[0].isdigit()
                ]
            for name in ("plain", "fixed", "candidate-20", "candidate-5"):
                worst = None
                terminal = []
                with (folder(root, "daily", idx, name) / "out").open() as rust:
                    for key, a, b in zip(
                        checks.dates(first, years, count),
                        wat,
                        csv.DictReader(rust),
                        strict=True,
                    ):
                        assert key == (int(a[0]), int(a[2]), int(a[1]))
                        assert key == (
                            int(b["ofe"]),
                            int(b["simulation_year"]) + first - 1,
                            int(b["julian_day"]),
                        )
                        x, y = float(a[5]), float(b["runoff_mm"])
                        if worst is None or abs(y - x) > worst[0]:
                            worst = (abs(y - x), *key, x, y)
                        if key[0] == count:
                            terminal.append((x, y))
                out.writerow([idx, name, *worst, *map(math.fsum, zip(*terminal))])


def pairs(root, dest):
    with ExitStack() as stack:
        out = writer(
            stack, dest, "pairs.csv", "parent,candidate,id,median_ratio,worst_pair"
        )
        with (root / "final/raw.csv").open() as f:
            rows = {
                (r["mode"], int(r["id"]), int(r["rep"])): float(r["wall_s"])
                for r in csv.DictReader(f)
            }
        for a, b in SCORED:
            for i in DEVELOPMENT:
                ratios = [rows[b, i, r] / rows[a, i, r] for r in (1, 2, 3)]
                out.writerow([a, b, i, median(ratios), max(ratios)])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    root, dest = map(lambda name: Path(name).resolve(), sys.argv[1:])
    dest.mkdir(exist_ok=True)
    budgets(root, dest)
    chemistry(root, dest)
    products(root)
    native(root, dest)
    pairs(root, dest)
