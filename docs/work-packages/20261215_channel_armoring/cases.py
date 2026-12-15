"""Shared design. Alpha and K multipliers are dimensionless."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SITES = {"black": ("10336660", 586, 306, 19), "bull": ("14139800", 783, 378, 160)}
ALPHAS = (0, 0.25, 0.5, 1, 2, 4, 8, 16)


def label(a, k=1):
    return f"a{a:g}_k{k:g}"


def run(work, site, case, alpha, deck):
    out = work / (site + "_" + case)
    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("WEPP_") and k != "STRESS"
    }
    env.update(ARMOR=str(alpha), AUDIT=str(out) + ".bin")
    if case == label(0):
        env["STRESS"] = str(work / (site + "_stress.bin"))
    with open(str(out) + ".log", "w") as log:
        subprocess.run(
            [
                work / "target/release/wepp-forest-rs",
                "watershed",
                deck,
                out,
                "--threads",
                "2",
            ],
            env=env,
            check=True,
            stdout=log,
            stderr=log,
        )
    for f in ["chan.out", "chanwb.out"] + (
        ["water_events.csv"] if case == label(0) else []
    ):
        assert (out / f).read_bytes() == (work / site / "routed" / f).read_bytes(), (
            site,
            case,
            f,
        )
    print(site, case, "matched", flush=True)


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(10) as pool:
        jobs = [
            pool.submit(run, w, site, label(a), a, w / site / "runs/pw0.run")
            for a in map(float, sys.argv[2:])
            for site in SITES
        ]
        for job in jobs:
            job.result()
