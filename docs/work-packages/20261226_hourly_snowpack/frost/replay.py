"""Replay the original N4 distributed failures with the Rust release CLI."""

import csv
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
N4 = HERE.parent / "n4"
work, exe = [Path(v).resolve() for v in sys.argv[1:]]
subprocess.run(
    ["sha256sum", "--quiet", "-c", N4 / "inputs.sha256"], cwd=work, check=True
)
with (N4 / "runs.csv").open() as f:
    runs = {(v["id"], v["key"]): v for v in csv.DictReader(f)}


def run(v):
    site, key = v["id"], v["key"]
    folder = work / site
    deck = folder / (key + ".toml")
    row = runs[site, key]
    assert hashlib.sha256(deck.read_bytes()).hexdigest() == row["sha256"]
    with (folder / (key + ".log")).open("x") as out:
        subprocess.run(
            [exe, "hillslopes", key, deck.name, "--threads", "1"],
            cwd=folder,
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )
    log = (folder / (key + ".log")).read_text()
    checks = re.findall(
        r"balance=(\w+) days=(\d+) drift_m3=(\S+) max_signed_m3=(\S+) bound_m3=(\S+) at=\((\d+), (\d+), (\d+)\)",
        log,
    )
    assert {check[0] for check in checks} == {
        "surface",
        "soil",
        "link",
        "lateral",
        "hill",
    }
    assert (folder / key / "interchange/H.wat.parquet").exists()
    for name, days, drift, peak, bound, year, j, ofe in checks:
        assert days == row["days"] and abs(float(peak)) <= float(bound)
        if name == "hill":
            summary = {
                "id": site,
                "key": key,
                "prior_stop": v["date"],
                "days": days,
                "drift_m3": drift,
                "max_signed_m3": peak,
                "bound_m3": bound,
                "year": year,
                "julian": j,
                "ofe": ofe,
            }
    print(site, key, days, flush=True)
    return summary


with (N4 / "failures.csv").open() as f, ThreadPoolExecutor(12) as pool:
    histories = list(pool.map(run, csv.DictReader(f)))
with (HERE / "repaired.csv").open("w") as f:
    writer = csv.DictWriter(f, histories[0].keys(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(histories)
