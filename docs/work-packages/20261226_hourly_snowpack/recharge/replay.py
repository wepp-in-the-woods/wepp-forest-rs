"""Repeat standard, paired distributed sample, and former-limit standard histories."""

import csv
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def run(job):
    label, row = job
    i = row["hill"]
    d = work / label
    d.mkdir(exist_ok=True)
    path = d / i / f"H{i}.hbp"
    exe = (
        work
        / ("former" if label == "former" else "build")
        / "target/release/wepp-forest-rs"
    )
    case = archive / "cedar" / ("S-legacy" if label == "former" else label)
    if not path.exists():
        with (d / f"{i}.csv").open("w") as log, (d / f"{i}.err").open("w") as err:
            subprocess.run(
                [
                    exe,
                    "hillslopes",
                    d / i,
                    case / f"runs/p{i}.run.toml",
                    "--threads",
                    "1",
                ],
                cwd=d,
                stdout=log,
                stderr=err,
                check=True,
            )
    if label == "former":
        assert (
            path.read_bytes()
            == (archive / "rain/former-limit/output" / path.name).read_bytes()
        )
    else:
        assert hashlib.sha256(path.read_bytes()).hexdigest() == row["pass_sha256"], (
            label,
            i,
        )


if __name__ == "__main__":
    archive, work = (Path(p).resolve() for p in sys.argv[1:3])
    jobs = []
    for label in sys.argv[4:]:
        case = "S-legacy" if label == "former" else label
        with (archive / "cedar" / case / "audit.csv").open() as f:
            for row in csv.DictReader(f):
                if case == "D-legacy" and (int(row["hill"]) - 1) % 10:
                    continue
                jobs.append((label, row))
    jobs.sort(key=lambda job: -float(job[1]["cpu_s"]))
    with ThreadPoolExecutor(int(sys.argv[3])) as pool:
        for i, _ in enumerate(pool.map(run, jobs), 1):
            if i % 100 == 0 or i == len(jobs):
                print(i, flush=True)
