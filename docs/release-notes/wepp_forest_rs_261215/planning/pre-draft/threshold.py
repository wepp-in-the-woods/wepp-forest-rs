"""Bracket the furrow decision on the first day with different application dates."""

import csv
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from basins import HASHES, checksum, env


def one(level, model):
    base = panel / "management/release_audit/furrow-depletion" / model
    work = dest / model / str(level)
    runs = work / "runs"
    shutil.copytree(base / "runs", runs)
    (work / "output").mkdir()
    p = runs / "furrow.dep"
    lines = p.read_text().splitlines()
    first, second = lines[3].split(), lines[3].split()
    assert first[6] == "0.3" and first[9] == "210"
    first[9] = "168"
    second[7] = "169"
    second[6] = f"{level / 10000:.4f}"
    p.write_text(
        "\n".join([*lines[:3], " ".join(first), " ".join(second), lines[4]]) + "\n"
    )
    if model == "beta":
        proc = subprocess.run(
            [exe / "beta_hill"],
            cwd=runs,
            env=env,
            input=(runs / "p2.run").read_bytes(),
            capture_output=True,
            check=True,
        )
        assert b"COMPLETED HILLSLOPE" in proc.stdout, proc.stdout[-350:]
        path = "output/H2.wat.dat"

        def daily(root):
            return [
                line.split()
                for line in (root / path).read_text().splitlines()
                if line.split() and line.split()[0].isdigit()
            ]

        amounts = lambda x: float(x[18])
    else:
        with (work / "daily.csv").open("wb") as f:
            subprocess.run(
                [exe / "rust", "run", "p2.run.toml"],
                cwd=runs,
                env=env,
                stdout=f,
                check=True,
            )

        def daily(root):
            with (root / "daily.csv").open() as f:
                return list(csv.DictReader(f))

        amounts = lambda x: float(x["irrigation_mm"])
    x, y = daily(base), daily(work)
    assert len(x) == len(y) == 365 and x[:168] == y[:168]
    if level == 3000:
        assert x == y
    return [
        model,
        level / 10000,
        amounts(y[168]),
        amounts(y[169]),
        sum(map(amounts, y)),
    ]


if __name__ == "__main__":
    panel, exe, dest = (Path(p).resolve() for p in sys.argv[1:])
    for prog in ("beta_hill", "rust"):
        assert checksum(exe / prog) == HASHES[prog]
    dest.mkdir()
    with ThreadPoolExecutor(6) as pool:
        results = list(
            pool.map(
                lambda pair: one(*pair),
                [(l, m) for l in range(2500, 3051) for m in ("beta", "rust")],
            )
        )
    with (dest / "threshold.csv").open("w") as f:
        table = csv.writer(f, lineterminator="\n")
        table.writerow(["version", "threshold", "day169_mm", "day170_mm", "annual_mm"])
        table.writerows(results)
