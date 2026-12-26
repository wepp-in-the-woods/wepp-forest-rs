"""Run the frozen matrix in scratch, preserving each output and every failure."""

import csv
import hashlib
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def replay(work, trace, workers):
    for name in ["masks.csv", "runs.csv", "inputs.sha256", "flags.csv"]:
        assert (work / name).read_bytes() == (HERE / name).read_bytes(), name
    subprocess.run(
        ["sha256sum", "--quiet", "-c", "inputs.sha256"], cwd=work, check=True
    )
    with (work / "runs.csv").open() as f:
        jobs = list(csv.DictReader(f))

    def run(row):
        folder = work / row["id"]
        key = row["key"]
        deck = folder / (key + ".toml")
        assert hashlib.sha256(deck.read_bytes()).hexdigest() == row["sha256"]
        path = folder / (key + ".log")
        if not path.exists():
            start = time.monotonic()
            with path.open("xb") as log:
                result = subprocess.run(
                    [trace, "hillslopes", key, deck.name, "--threads", "1"],
                    cwd=folder,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=False,
                )
            print(
                row["id"],
                key,
                result.returncode,
                round(time.monotonic() - start, 2),
                flush=True,
            )
        return (folder / key / "interchange/H.wat.parquet").exists()

    with ThreadPoolExecutor(max_workers=workers) as pool:
        ok = list(pool.map(run, jobs))
    failures = [(a["id"], a["key"]) for a, b in zip(jobs, ok, strict=True) if not b]
    print("completed", sum(ok), "failures", failures)
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    replay(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3]))
