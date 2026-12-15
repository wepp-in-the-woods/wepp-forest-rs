"""Replay a paired design, changing the two channel parameter records together."""

import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

from cases import SITES, run


def controls(site):
    return {
        "halfK": (0, 0.5, 1),
        "doubleK": (0, 2, 1),
        "shear": (0, 1, 1.5),
        "gradient": (0, 1, None),
    }


def stage(work, site, case, k, ratio):
    src = work / site
    root = work / "decks" / (site + "_" + case)
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").symlink_to(src / "output")
    _, _, n, tau = SITES[site]
    if ratio is None:
        m = pd.read_csv(work / "report" / (site + "_network.csv"))
        area = np.log(m.area_m2.to_numpy())
        x = (area - area.min()) / (area.max() - area.min())
        shear = tau * (50 / 19) ** x
    else:
        shear = np.repeat(tau * ratio, n)
    for f in (src / "runs").iterdir():
        if re.match(r"p\d", f.name):
            continue
        dest = runs / f.name
        if f.name not in ("pw0.chn", "pw0.sol"):
            dest.symlink_to(f)
            continue
        first, step, col = (12, 10, 1) if f.suffix == ".chn" else (3, 3, 6)
        lines = f.read_bytes().splitlines(keepends=True)
        for row, target in zip(
            [j for j in range(first, len(lines), step) if lines[j].strip()],
            shear,
            strict=True,
        ):
            a, b = list(re.finditer(rb"\S+", lines[row]))[col : col + 2]
            assert float(a[0]) == 1e-6 and float(b[0]) == tau
            lines[row] = (
                lines[row][: a.start()]
                + f"{1e-6 * k:.16g} {target:.16g}".encode()
                + lines[row][b.end() :]
            )
        dest.write_bytes(b"".join(lines))
    return runs / "pw0.run"


def execute(work, jobs):
    with ThreadPoolExecutor(10) as pool:
        futures = [
            pool.submit(run, work, site, case, alpha, stage(work, site, case, k, r))
            for site, case, alpha, k, r in jobs
        ]
        for job in futures:
            job.result()


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    execute(
        work,
        [
            (site, name, *values)
            for site in SITES
            for name, values in controls(site).items()
        ],
    )
