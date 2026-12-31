"""Manual R4d hills. Run after the network series. Each solve starts in a new folder."""

import concurrent.futures as cf
import csv
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pandas as pd
from bench_network import R4, read, sha

CPUS = set(range(1, 12)) | set(range(13, 24))
WORKERS = len(CPUS)


def job(x, root, arm, h):
    run = root / str(h)
    deck = x / "inputs" / ("A" if arm == "A" else "M") / f"p{h}.run.toml"
    with (run / "pass.hbp").open("xb") as out, (run / "log").open("xb") as log:
        subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "%e,%U,%S,%M",
                "-o",
                "usage",
                x / "solver",
                "write-pass",
                deck,
            ],
            cwd=run,
            stdout=out,
            stderr=log,
            check=True,
        )


def check(x, root, arm, block, h, ref):
    run = root / str(h)
    wall, user, system, rss = (run / "usage").read_text().strip().split(",")

    # Compare the R2 diagnostic streams too. Only timing and the absolute
    # deck prefix are machine-specific. All state and balance lines count.
    def science(path):
        body = path.read_bytes().split(b" deck=", 1)[1].split(b"\n", 1)[1]
        return body.rsplit(b"cost,", 1)[0]

    log = science(run / "log")
    if log != science(x / arm / str(h) / "log"):
        a = science(x / arm / str(h) / "log").splitlines()
        b = log.splitlines()
        line = next(
            (i for i, (u, v) in enumerate(zip(a, b)) if u != v), min(len(a), len(b))
        )
        raise ValueError((arm, h, line, a[line : line + 1], b[line : line + 1]))
    hashes = {}
    for name, key in [
        ("pass.hbp", "hbp"),
        ("water", "water_sha"),
        ("terminal", "terminal_sha"),
    ]:
        hashes[key] = sha(run / name)
        assert hashes[key] == ref[key], (arm, block, h, key, hashes[key], ref[key])
    return {
        "arm": arm,
        "block": block,
        "hill": h,
        "wall_s": wall,
        "user_s": user,
        "system_s": system,
        "rss_kib": rss,
        "pass_bytes": (run / "pass.hbp").stat().st_size,
        "log_sha": hashlib.sha256(log).hexdigest(),
        **hashes,
    }


def write(path, rows):
    with path.open("w") as f:
        w = csv.DictWriter(f, list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def batch(x, w, arm, block, order, refs):
    root = w / f"hill-{block}-{arm}"
    stamp = root / "verified.json"
    if stamp.exists():
        return json.loads(stamp.read_text())
    root.mkdir()
    src = x / "inputs" / ("A" if arm == "A" else "M")
    # Same input warming and fraction staging for every block. Outside timing.
    for p in sorted(src.iterdir()):
        if p.is_file():
            p.read_bytes()
    for h in order:
        (root / str(h)).mkdir()
        shutil.copyfile(x / arm / str(h) / "fractions", root / str(h) / "fractions")
    print(time.ctime(), root.name, "start", flush=True)
    start = time.monotonic()
    with cf.ThreadPoolExecutor(WORKERS) as pool:
        list(pool.map(lambda h: job(x, root, arm, h), order))
    elapsed = time.monotonic() - start
    (root / "elapsed").write_text(f"{elapsed:.6f}\n")
    print(time.ctime(), root.name, "elapsed", elapsed, flush=True)
    with cf.ThreadPoolExecutor(6) as pool:
        rows = list(
            pool.map(
                lambda h: check(x, root, arm, block, h, refs[arm, h]), sorted(order)
            )
        )
    write(root / "workers.csv", rows)
    result = {
        "arm": arm,
        "block": block,
        "wall_s": round(elapsed, 6),
        "cpu_s": round(sum(float(r["user_s"]) + float(r["system_s"]) for r in rows), 2),
        "max_worker_kib": max(int(r["rss_kib"]) for r in rows),
        "pass_bytes": sum(r["pass_bytes"] for r in rows),
        "workers_sha": sha(root / "workers.csv"),
    }
    stamp.write_text(json.dumps(result) + "\n")
    # The frozen R4 tree already contains these exact bytes. Remove only
    # the verified duplicates just generated in this batch.
    for h in order:
        for name in ["pass.hbp", "water", "terminal", "log"]:
            (root / str(h) / name).unlink()
    return result


def main(x, w):
    os.sched_setaffinity(0, CPUS)
    assert os.sched_getaffinity(0) == CPUS
    assert sha(x / "solver") == next(
        line.split()[0]
        for line in (R4 / "router.sha256").read_text().splitlines()
        if line.endswith("  experimental_hill")
    )
    cases = pd.read_csv(R4 / "cases.csv")
    refs = {(r["arm"], int(r["hill"])): r for r in read("handoff.csv.gz")}
    sequence = {}
    for arm in ["A", "D0"]:
        group = cases[cases.arm == arm].copy()
        assert len(group) == 864 and group.source.eq(arm).all()
        group["weight"] = group.length * group.ofes
        sequence[arm] = group.sort_values("weight", ascending=False).hill.tolist()
        assert sorted(sequence[arm]) == list(range(1, 865))
        for r in group.itertuples():
            assert sha(x / arm / str(r.hill) / "fractions") == r.fraction_sha
            assert (
                sha(x / "inputs" / ("A" if arm == "A" else "M") / f"p{r.hill}.sol")
                == r.soil_sha
            )
    assert sequence["A"] == sequence["D0"]
    results = []
    for i in range(2):  # Warm-up and the one requested pair.
        for a in ["A", "D0"] if i % 2 else ["D0", "A"]:
            row = batch(x, w, a, i, sequence[a], refs)
            assert row["workers_sha"] == sha(w / f"hill-{i}-{a}/workers.csv")
            results.append(row)
            write(w / "results/hills.csv", results)
            print(time.ctime(), row, flush=True)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main(*(Path(p).resolve() for p in sys.argv[1:]))
