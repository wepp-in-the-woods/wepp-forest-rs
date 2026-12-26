"""Run the instrumented N5 hillslopes in scratch and require the archived passes."""

import csv
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

archive, work = (Path(i).resolve() for i in sys.argv[1:3])
exe = work / "build/target/release/wepp-forest-rs"


def run(job):
    basin, case, row = job
    i = row["hill"]
    d = work / basin / case
    d.mkdir(exist_ok=True, parents=True)
    out = d / i
    target = out / f"H{i}.hbp"
    if not target.exists():
        with (d / f"{i}.csv").open("w") as log, (d / f"{i}.err").open("w") as err:
            subprocess.run(
                [
                    exe,
                    "hillslopes",
                    out,
                    archive / basin / case / f"runs/p{i}.run.toml",
                    "--threads",
                    "1",
                ],
                cwd=d,
                stdout=log,
                stderr=err,
                check=True,
            )
    assert hashlib.sha256(target.read_bytes()).hexdigest() == row["pass_sha256"], (
        basin,
        case,
        i,
    )


if __name__ == "__main__":
    jobs = []
    for basin in ("cedar", "blackwood"):
        for case in sys.argv[4:]:
            with (archive / basin / case / "audit.csv").open() as f:
                jobs.extend((basin, case, r) for r in csv.DictReader(f))
    jobs.sort(key=lambda v: -float(v[2]["cpu_s"]))
    with ThreadPoolExecutor(int(sys.argv[3])) as pool:
        for n, _ in enumerate(pool.map(run, jobs), 1):
            if n % 200 == 0 or n == len(jobs):
                print(n, flush=True)
