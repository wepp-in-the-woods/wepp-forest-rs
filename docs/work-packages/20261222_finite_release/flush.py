"""Follow up the clean-water contrast at matched grid and clock settings."""

import csv
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run_release import sweep

CASES = [
    (seq, n, c)
    for seq in ("clear0", "clear")
    for n, c in (
        (128, 0.09375),
        (256, 0.1875),
        (512, 0.375),
        (256, 0.375),
        (256, 0.09375),
    )
]


def run(root):
    lab = root / "lab"

    def one(case):
        seq, n, c = case
        folder = root / f"flush-{seq}-{n}-{c}"
        folder.mkdir()
        shutil.copy(lab / "inputs.csv", folder)
        subprocess.run(
            [
                lab / "target/release/waves",
                "1641",
                "pond",
                seq,
                str(n),
                str(c),
                "1",
                "off",
                "plane",
            ],
            cwd=folder,
            check=True,
        )
        rows = sweep.read(folder / "results.csv")
        return [r for r in rows if r["phase"] == "tail"]

    with ThreadPoolExecutor(10) as pool:
        rows = [r for group in pool.map(one, CASES) for r in group]
    with (root / "flush.csv").open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
