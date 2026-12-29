"""One unprobed pair on the 15 sentinels. Keep the two waves and router serial."""

import concurrent.futures
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
from freeze import ARMS, check, sha
from hills import HILLS


def measure(x, s):
    solver = x / "solver"
    samples = []
    for arm in ARMS:

        def launch(h, arm=arm):
            src = x / arm / str(h)
            dst = s / "control" / arm / str(h)
            dst.mkdir(parents=True)
            shutil.copyfile(src / "fractions", dst / "fractions")
            run = x / "inputs" / ("A" if arm == "A" else "M") / f"p{h}.run.toml"
            with (dst / "pass.hbp").open("xb") as out, (dst / "log").open("x") as log:
                subprocess.run(
                    [
                        "/usr/bin/time",
                        "-f",
                        "%e,%U,%S,%M",
                        "-o",
                        dst / "time",
                        "taskset",
                        "-c",
                        str(2 + HILLS.index(h)),
                        solver,
                        "write-pass",
                        run,
                    ],
                    cwd=dst,
                    stdout=out,
                    stderr=log,
                    check=True,
                )
            return list(map(float, (dst / "time").read_text().split(",")))

        start = time.monotonic()
        with concurrent.futures.ThreadPoolExecutor(len(HILLS)) as pool:
            times = list(pool.map(launch, HILLS))
        elapsed = time.monotonic() - start
        for h, (wall, user, system, rss) in zip(HILLS, times):
            for name in ["water", "terminal", "pass.hbp"]:
                check(s / "control" / arm / str(h) / name, sha(x / arm / str(h) / name))
            samples.append(
                [arm, h, 2 + HILLS.index(h), wall, user + system, int(rss), elapsed]
            )
        print(arm, elapsed, flush=True)
    pd.DataFrame(
        samples,
        columns=["arm", "hill", "core", "wall_s", "cpu_s", "rss_kib", "batch_wall_s"],
    ).to_csv(s / "results/baseline.csv", index=False, float_format="%.9g")


if __name__ == "__main__":
    measure(*map(Path, sys.argv[1:]))
