"""Manual layer audit of both Rust histories. Verify each replayed pass before use."""

import csv
import hashlib
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

archive = Path(sys.argv[1]).resolve() / "P25/full"
root = Path(sys.argv[2]).resolve()
study = Path(__file__).resolve().parents[1] / "calibrated"
exe = root / "tree/target/release/wepp-forest-rs"


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(job):
    mode, row = job
    h = row["hill"]
    case = archive / mode
    runfile = case / f"runs/p{h}.run.toml"
    assert digest(runfile) == row["deck_sha256"]
    folder = root / mode / h
    log = folder.with_suffix(".log")
    passfile = folder / f"H{h}.hbp"
    if not passfile.exists():
        with log.open("wb") as out:
            subprocess.run(
                [exe, "hillslopes", folder, runfile, "--threads", "1"],
                stdout=out,
                stderr=out,
                check=True,
            )
    assert digest(passfile) == row["hbp_sha256"], (mode, h)
    return mode, h


if __name__ == "__main__":
    jobs = []
    for mode in ("standard", "distributed"):
        (root / mode).mkdir(exist_ok=True)
        with (study / f"{mode}-passes.csv").open() as f:
            rows = sorted(csv.DictReader(f), key=lambda r: -float(r["seconds"]))
        jobs.extend((mode, r) for r in rows)
    jobs.sort(key=lambda x: -float(x[1]["seconds"]))
    with ThreadPoolExecutor(int(sys.argv[3])) as pool:
        for result in pool.map(run, jobs):
            print(*result, flush=True)
