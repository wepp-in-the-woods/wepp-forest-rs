"""Predeclared sensitivity, controls and transfer on a new switch sequence."""

import csv
import itertools
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
LAWS = ("bulk", "parent", "initial", "update")
BLENDS = ("fine", "coarse")
BASE = (128, 512)
GRIDS = (
    (64, 512),
    (256, 512),
    (128, 256),
    (128, 1024),
    (128, 128),
    (256, 256),
    (512, 512),
)
KEY = ["blend", "sequence", "law", "rate", "access", "n", "steps"]


def cases(transfer=False):
    orders = ("middle",) if transfer else ("early", "late")
    for row in itertools.product(BLENDS, orders, LAWS, (0.5, 1, 2), (0.25, 0.5, 1)):
        for g in (BASE, *GRIDS):
            yield *row, *g
    if transfer:
        return
    for law in LAWS:
        yield "parent", "early", law, 1, 1, *BASE
        yield "absent", "early", law, 1, 1, *BASE
        yield "fine", "early", law, 1, 0, *BASE
        yield "fine", "early", law, 0, 1, *BASE


def lines(transfer=False):
    return [",".join(map(str, row)) for row in cases(transfer)]


def read(file):
    with file.open() as f:
        return list(csv.DictReader(f))


def run(root, transfer):
    lab = root / "lab"
    subset = lines(transfer)

    def one(item):
        i, case = item
        folder = root / ("reserve" if transfer else "main") / str(i)
        folder.mkdir(parents=True)
        shutil.copy(lab / "inputs.csv", folder)
        (folder / "cases").write_text(case + "\n")
        subprocess.run([lab / "target/release/waves"], check=True, cwd=folder)
        return folder

    with ThreadPoolExecutor(12) as pool:
        dirs = list(
            pool.map(
                one,
                enumerate(
                    ["\n".join(subset[i : i + 8]) for i in range(0, len(subset), 8)]
                ),
            )
        )
    dest = root / ("complete" if transfer else "primary")
    dest.mkdir()
    for name in [
        "runs.csv",
        "fine.csv",
        "balance.csv",
        "history.csv",
        "plateau.csv",
        "weights.csv",
    ]:
        with (dest / name).open("wb") as out:
            if transfer:
                out.write((root / "primary" / name).read_bytes())
            for i, d in enumerate(dirs):
                path = d / name
                if name in ("plateau.csv", "weights.csv") and (i or transfer):
                    assert path.read_bytes() == (root / "main/0" / name).read_bytes()
                    continue
                with path.open("rb") as stream:
                    if i or transfer:
                        next(stream)
                    shutil.copyfileobj(stream, out)
    print(len(subset), "transfer" if transfer else "primary", "cases", dest)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), "--reserve" in sys.argv)
