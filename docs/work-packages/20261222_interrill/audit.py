"""Compare the full histories using direct class export, independent of tdet - tdep."""

import csv
import math
import sys
from pathlib import Path

import pyarrow.parquet as pq

root, kamloops, connected = [Path(x).resolve() for x in sys.argv[1:]]


def rows(out):
    return pq.read_table(out / "interchange/H.pass.parquet").to_pylist()


def mass(r):
    return r["runvol"] * sum(r[f"sedcon_{n}"] for n in range(1, 6))


def totals(data):
    det = sum(r["tdet"] for r in data)
    dep = sum(r["tdep"] for r in data)
    export = sum(map(mass, data))
    assert abs(det - dep - export) <= 1e-7 * max(det, dep + export)
    return [det, dep, export]


def write(name, keys, data):
    with (root / name).open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(keys.split())
        for row in data:
            writer.writerow(
                [format(x, ".12g") if isinstance(x, float) else x for x in row]
            )


summary = []
for case in (45, 1, 925, 1143, 1617, 1660, 1641, 459, 485):
    after = root / f"new/{case}/out"
    before = (
        kamloops / "8/output" if case == 45 else connected / f"control/{case}/output"
    )
    previous = [r for r in rows(before) if r["wepp_id"] == (45 if case == 45 else 1)]
    current = rows(after)
    for table in ["wat", "peak", "soil"]:
        path = f"interchange/H.{table}.parquet"
        old = pq.read_table(
            before / path, filters=[("wepp_id", "=", 45 if case == 45 else 1)]
        )
        assert old.equals(pq.read_table(after / path)), (case, table)
    for a, b in zip(previous, current, strict=True):
        for k in ("year", "julian", "runvol", "sbrunv", "peakro", "drrunv", "gwbfv"):
            assert a[k] == b[k], (case, k, a[k], b[k])
    changes = [abs(mass(a) - mass(b)) for a, b in zip(previous, current, strict=True)]
    idx = changes.index(max(changes))
    r = current[idx]
    summary.append(
        [
            case,
            len(current),
            sum(a["runvol"] for a in current),
            *totals(previous),
            *totals(current),
            sum(changes),
            *(
                [r["year"], r["julian"], mass(previous[idx]), mass(r)]
                if changes[idx]
                else [""] * 4
            ),
        ]
    )
write(
    "histories.csv",
    "case days runoff_m3 old_det_kg old_dep_kg old_export_kg det_kg dep_kg export_kg abs_daily_change_kg max_year max_day max_day_old_kg max_day_new_kg",
    summary,
)

grid = []
for case in sorted((root / "grid").glob("[0-9]*-*")):
    data = rows(case / "out")
    assert len(data) == 366
    assert [r["julian"] for r in data if r["tdet"] or r["tdep"] or mass(r)] == [
        208,
        314,
    ]
    grid.append(
        [
            *case.name.split("-"),
            *totals(data),
            *[v for d in (208, 314) for v in totals([data[d - 1]])],
        ]
    )
assert len(grid) == 34
write(
    "grid.csv",
    "dx_m divisor det_kg dep_kg export_kg det208_kg dep208_kg export208_kg det314_kg dep314_kg export314_kg",
    grid,
)

assert (root / "new/standard/out/H45.hbp").read_bytes() == (
    kamloops / "standard/output/H45.hbp"
).read_bytes()
before = kamloops / "8/output"
after = root / "net/8/output"
assert [
    n
    for n in range(1, 54)
    if (before / f"H{n}.hbp").read_bytes() != (after / f"H{n}.hbp").read_bytes()
] == [45]
for path in (before, after):
    with (path / "sediment_budget.csv").open() as f:
        budget = list(csv.DictReader(f))
    assert len(budget) == 366
    print(
        path,
        *(
            math.fsum(float(row[k]) for row in budget)
            for k in ["hills_kg", "outlet_kg"]
        ),
        max(abs(float(row["max_class_error_kg"])) for row in budget),
    )

for case in (1617, 1660):
    keys = ("year", "julian_day", "ofe", "species", "operations")
    with (
        (root / f"new/{case}/budget.csv").open() as new,
        (connected / f"control/{case}/budget.csv").open() as old,
    ):
        last = {}
        error = 0.0
        for a, b in zip(csv.DictReader(old), csv.DictReader(new), strict=True):
            assert all(a[k] == b[k] for k in keys)
            error = max(error, abs(float(b["scaled_residual"])))
            last[b["ofe"], b["species"]] = b
        print(case, "worst scaled chemistry residual", error)
        assert last and all(
            float(r[k]) == 0
            for r in last.values()
            for k in ("pending_attached_kg", "pending_dissolved_kg")
        )
