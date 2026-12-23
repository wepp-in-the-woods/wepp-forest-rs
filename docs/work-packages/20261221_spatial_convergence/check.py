"""Compare the corrected anchors and isolate lateral inflow on the precision day."""

import csv
import sys
from itertools import islice
from pathlib import Path
from statistics import median

from study import W, modes, suffix

# isort: split
# study installs the W06 package path.
from balances import audit, postings


def records(path, name):
    with (path / (name + ".csv")).open() as f:
        next(f)
        for row in csv.reader(f):
            row[1] = row[1].removesuffix("m")
            if name == "events":
                # W06 compared with its parent. This study pairs with fixed 32.
                del row[9]
            if name == "grid" and path != W:
                row = row[:4] + row[5:7]
            yield tuple(row)


def verify(root, dest):
    for name in ("absolute", "events", "budgets", "grid"):
        expected = list(records(W, name))
        actual = set(records(dest, name))
        assert expected and all(r in actual for r in expected), name
        print(name, len(expected), "anchor records reproduced")
    with (dest / "precision.csv").open("w") as stream:
        out = csv.writer(stream, lineterminator="\n")
        out.writerow(
            [
                "id",
                "mode",
                "date",
                "ofe",
                "opening_m3",
                "closing_m3",
                "input_m3",
                "loss_m3",
                "lateral_in_m3",
                "lateral_out_m3",
                "return_m3",
            ]
        )
        for m in modes(1143):
            path = root / "hist/1143" / ("probe" + suffix(m))
            series = zip(audit.days(path / "log", 1143), postings(path))
            day, (_, sinks) = next(islice(series, 859, 860))
            assert day[0] == (2022, 129)
            out.writerow(
                [
                    1143,
                    m,
                    audit.stamp(day),
                    3,
                    *day[2][2],
                    sinks[1][-1],
                    sinks[2][-1],
                    day[1][2][32],
                ]
            )
    # A05 serial reference in a different series. No concurrent archive ratios.
    old = W.parent / "20261221_hydrology_architecture/base.csv"
    with old.open() as f:
        base = {
            (r["id"], r["rep"]): float(r["wall_s"])
            for r in csv.DictReader(f)
            if r["mode"] == "trial"
        }
    with (dest / "final.csv").open() as f:
        rows = list(csv.DictReader(f))
    with (dest / "historical.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(["id", "mode", "median_stage1_over_current"])
        for i, m in sorted({(r["id"], r["mode"]) for r in rows}):
            if m == "native":
                continue
            ratios = [
                base[i, r["rep"]] / float(r["wall_s"])
                for r in rows
                if r["id"] == i and r["mode"] == m and r["rep"] != "0"
            ]
            assert len(ratios) == 3
            out.writerow([i, m, median(ratios)])


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Assertions required")
    verify(*map(Path, sys.argv[1:]))
