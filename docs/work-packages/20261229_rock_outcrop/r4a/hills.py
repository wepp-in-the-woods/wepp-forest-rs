"""Profile long histories on sentinel hills, reserving router CPUs and SMT siblings."""

import concurrent.futures
import shutil
import subprocess
import sys
from pathlib import Path

from freeze import ARMS, check, rows, sha

HILLS = [1, 10, 16, 95, 143, 149, 178, 198, 219, 410, 411, 790, 793, 796, 862]


def run(x, s):
    solver = s / "probe/target/release/wepp-forest-rs"
    costs = {
        (r["arm"], int(r["hill"])): float(r["cpu_s"]) for r in rows("hill_cost.csv")
    }

    def replay(key):
        a, h = key
        dest = s / a / str(h)
        dest.mkdir(parents=True)
        src = x / a / str(h)
        shutil.copyfile(src / "fractions", dest / "fractions")
        control = x / "inputs" / ("A" if a == "A" else "M") / f"p{h}.run.toml"
        with (dest / "pass.hbp").open("xb") as out, (dest / "log").open("x") as log:
            subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "cost,%e,%U,%S,%M",
                    "taskset",
                    "-c",
                    "2-11,26-35",
                    solver,
                    "write-pass",
                    control,
                ],
                cwd=dest,
                stdout=out,
                stderr=log,
                check=True,
            )
        for name in ["water", "terminal", "pass.hbp"]:
            check(dest / name, sha(src / name))
        assert (dest / "probe").stat().st_size == 8766 * 23 * 8
        print(a, h, "matched", flush=True)

    jobs = sorted([(a, h) for a in ARMS for h in HILLS], key=costs.get, reverse=True)
    with concurrent.futures.ThreadPoolExecutor(16) as pool:
        list(pool.map(replay, jobs))


if __name__ == "__main__":
    run(*map(Path, sys.argv[1:]))
