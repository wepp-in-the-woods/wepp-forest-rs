"""Run the 16 complete staged N5 histories in scratch, without scoring."""

import csv
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from stage import HERE, digest, sha

work = Path(sys.argv[1]).resolve()
exe = work / "trace/target/release/wepp-forest-rs"
workers = int(sys.argv[2])
with (HERE / "inputs.csv").open() as f:
    runs = list(csv.DictReader(f))
assert (work / "inputs.csv").read_bytes() == (HERE / "inputs.csv").read_bytes()


def home(row):
    return work / row["basin"] / (row["mode"] + "-" + row["case"])


def execute(case, name, args):
    start = time.monotonic()
    with (
        (case / (name + ".err")).open("xb") as err,
        (case / (name + ".log")).open("xb") as log,
    ):
        status = subprocess.run(
            ["/usr/bin/time", "-f", "cost %e %U %S %M", *args],
            cwd=case,
            stdout=log,
            stderr=err,
            check=False,
        )
    if status.returncode:
        print(
            "FAILED",
            case,
            name,
            (case / (name + ".err")).read_text()[-550:],
            flush=True,
        )
        return False
    return round(time.monotonic() - start, 2)


def hill(case, i):
    name = str(i)
    target = case / "output" / f"H{i}.hbp"
    if target.exists():
        return True
    out = case / "hills" / name
    status = execute(
        case,
        name,
        [exe, "hillslopes", out, case / f"runs/p{i}.run.toml", "--threads", "1"],
    )
    if status:
        os.link(out / target.name, target)
    return status


def route(case):
    deck = "width.toml" if case.parent.name == "blackwood" else "pw0.run.toml"
    print("routing", case, flush=True)
    if (case / "out/sediment_budget.csv").exists():
        return True
    return execute(
        case,
        "route",
        [
            work / "model",
            "watershed",
            "runs/" + deck,
            "out",
            "--threads",
            "10",
            "--pass-memory-mib",
            "4096",
        ],
    )


def check(case, row):
    hashes = {p.name: sha(p) for p in (case / "runs").iterdir()}
    assert len(hashes) == int(row["files"]) and digest(hashes) == row["sha256"], case


byname = {home(row): row for row in runs}
with ThreadPoolExecutor(10) as pool:
    list(pool.map(check, byname, runs))
print("verified all", time.ctime(), flush=True)
order = {
    int(a): float(b)
    for a, b, c in (line.split() for line in Path(sys.argv[3]).read_text().splitlines())
}
failures = set()
pending = {}
routes = {}
with ThreadPoolExecutor(workers) as pool, ThreadPoolExecutor(1) as routing:
    counts = {}
    for row in sorted(
        runs,
        key=lambda r: (
            ["legacy", "both", "phase", "pack"].index(r["case"]),
            r["mode"],
            r["basin"],
        ),
    ):
        case = home(row)
        for sub in ["output", "hills"]:
            (case / sub).mkdir(exist_ok=True)
        counts[case] = 0
        ids = range(1, int(row["hills"]) + 1)
        if row["basin"] == "blackwood":
            ids = sorted(ids, key=order.get, reverse=True)
        for i in ids:
            pending[pool.submit(hill, case, i)] = case
    for job in as_completed(pending):
        case = pending[job]
        if not job.result():
            failures.add(case)
        counts[case] += 1
        if counts[case] % 50 == 0:
            print(time.ctime(), case, counts[case], flush=True)
        if counts[case] == int(byname[case]["hills"]) and case not in failures:
            routes[case] = routing.submit(route, case)
    for case, future in routes.items():
        if not future.result():
            failures.add(case)
print("finished", time.ctime(), failures, flush=True)
if failures:
    raise SystemExit(1)
