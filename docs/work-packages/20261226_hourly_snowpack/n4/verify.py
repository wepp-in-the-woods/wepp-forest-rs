"""Independently replay failures with an uninstrumented release executable."""

import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

work, exe = (Path(s).resolve() for s in sys.argv[1:3])


def check(row):
    key = row["key"]
    if "parent" in sys.argv[3:] and row["case"] in ["pack", "both"]:
        return
    folder = work / row["id"]
    if (folder / key / "interchange/H.wat.parquet").exists():
        return
    err = subprocess.run(
        [exe, "hillslopes", "verify-" + key, key + ".toml", "--threads", "1"],
        cwd=folder,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        check=False,
    )
    message = next(
        v
        for v in (folder / (key + ".log")).read_text().splitlines()
        if "[simulation]" in v
    )
    assert err.returncode and message in err.stdout, err.stdout
    print(row["id"], key, message, flush=True)


with (work / "runs.csv").open() as f, ThreadPoolExecutor(max_workers=8) as pool:
    list(pool.map(check, csv.DictReader(f)))
