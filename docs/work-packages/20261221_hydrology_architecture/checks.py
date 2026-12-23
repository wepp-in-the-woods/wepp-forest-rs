"""Compatibility, management and native daily runoff checks for Stage 2A."""

import csv
import io
import math
import sys
import tempfile
from pathlib import Path

from bench import CASES
from plan import CHALLENGE, DEVELOPMENT, HERE
from work import compare

sys.path.insert(0, str(HERE.parent / "20261221_distributed_hydrology"))
import evidence
from replay import dates


def daily(work, idx, w):
    controls = work / "controls" / str(idx) / "1"
    verify = work / "verify" / str(idx) / "1"
    clean = work / "clean" / str(idx) / "1"
    for file in ("out", "budget.csv"):
        if (controls / "control" / file).exists():
            assert (
                (controls / "control" / file).read_bytes()
                == (controls / "plain" / file).read_bytes()
                == (verify / "plain" / file).read_bytes()
                == (clean / "plain" / file).read_bytes()
            )
            assert (
                (controls / "mesh" / file).read_bytes()
                == (verify / "sparse" / file).read_bytes()
                == (clean / "fixed" / file).read_bytes()
            )
    row = CASES[idx]
    year, years, n = (int(row[k]) for k in ("first_year", "years", "ofes"))
    native = next((work / "base" / str(idx) / "1/native/output").glob("*.wat.dat"))
    for model in ("plain", "sparse", "sparse-20"):
        with native.open() as stream, (verify / model / "out").open() as out:
            data = (s.split() for s in stream if s.strip() and s.split()[0].isdigit())
            worst = None
            terminal = []
            for key, a, b in zip(
                dates(year, years, n), data, csv.DictReader(out), strict=True
            ):
                assert key == (int(a[0]), int(a[2]), int(a[1]))
                assert key == (
                    int(b["ofe"]),
                    int(b["simulation_year"]) + year - 1,
                    int(b["julian_day"]),
                )
                x, y = float(a[5]), float(b["runoff_mm"])
                if worst is None or abs(x - y) > worst[0]:
                    worst = (abs(x - y), *key, x, y)
                if key[0] == n:
                    terminal.append((x, y))
            w.writerow([idx, model, *worst, *map(math.fsum, zip(*terminal))])


def products(work, idx):
    for r in range(1, 4):
        for series, dx in [("paired", 20), ("refine", 5)]:
            pair = work / series / str(idx) / str(r)
            compare(pair / f"mesh-{dx}", pair / f"sparse-{dx}")
    for folder, mode in [
        ("base", "trial"),
        ("sweep", "mesh-20"),
        ("paired", "sparse-20"),
    ]:
        root = work / folder / str(idx)
        for r in (2, 3):
            compare(root / "1" / mode, root / str(r) / mode)


def physical(path):
    with path.open() as stream:
        for line in stream:
            if line.startswith(("MASS ", "WATER ", "EXIT ", "balance=")):
                yield line
            if line.startswith("FLOW "):
                # Elapsed time and storage of replay records change.
                fields = line.split()
                yield fields[:10] + fields[12:-1]


def chemistry(work, dest):
    # Reuse the qualified independent kg ledger on each mesh.
    with (
        tempfile.TemporaryDirectory() as directory,
        (dest / "chemistry.csv").open("w") as stream,
    ):
        header = (
            (HERE.parent / "20261221_distributed_hydrology" / "chemistry.csv")
            .read_text()
            .splitlines()[0]
        )
        stream.write("spacing_m," + header + "\n")
        for dx in (1, 2, 5, 10, 20):
            evidence.work = Path(directory) / str(dx)
            for idx in (1617, 1660):
                folder = evidence.work / str(idx)
                folder.mkdir(parents=True)
                old = work / "base" / str(idx) / "1/trial/budget.csv"
                new = work / "sweep" / str(idx) / "1" / f"mesh-{dx}" / "budget.csv"
                for path, name in [(old, "control"), (new, "trial")]:
                    (folder / (name + ".wq.csv")).symlink_to(path)
                with old.open() as a, new.open() as b:
                    for x, y in zip(csv.DictReader(a), csv.DictReader(b), strict=True):
                        assert all(
                            x[k] == y[k]
                            for k in (
                                "ofe",
                                "year",
                                "julian_day",
                                "species",
                                "operations",
                            )
                        )
                records = io.StringIO()
                evidence.chemistry(idx, csv.writer(records))
                for row in csv.reader(records.getvalue().splitlines()):
                    if row[1] == "trial":
                        csv.writer(stream, lineterminator="\n").writerow(
                            [dx, idx, "mesh", *row[2:]]
                        )


def main():
    work, dest = (Path(s).resolve() for s in sys.argv[1:3])
    with (dest / "native.csv").open("w") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(
            [
                "id",
                "model",
                "max_Q_mm",
                "ofe",
                "year",
                "julian",
                "native_mm",
                "rust_mm",
                "sum_native_mm",
                "sum_rust_mm",
            ]
        )
        for idx in DEVELOPMENT:
            daily(work, idx, w)
            products(work, idx)
    for idx in DEVELOPMENT + CHALLENGE:
        a, b = ("detail", "compact") if idx in DEVELOPMENT else ("stress", "confirm")
        left = work / a / str(idx) / "1/observed-20"
        right = work / b / str(idx) / "1/pruned-20"
        if idx in CHALLENGE:
            assert (left / "out").read_bytes() == (right / "out").read_bytes()
        for x, y in zip(physical(left / "log"), physical(right / "log"), strict=True):
            assert x == y, (idx, x, y)
    chemistry(work, dest)


if __name__ == "__main__":
    main()
