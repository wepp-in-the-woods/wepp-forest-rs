"""Resume interrupted distributed batches. Keep and verify every completed pass before resuming."""

import csv
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from common import cal, digest, run, sys, work

ratio = sys.argv[3]
mode = "C" + ratio
case = run(mode)
model = case.parent / "model"
assert digest(model) == (case / "model.sha256").read_text().strip()
output = case / "output"
done = set()
with (case / "passes.csv").open() as f:
    for row in csv.DictReader(f):
        h = int(row["hill"])
        assert h not in done
        done.add(h)
        assert digest(output / f"H{h}.hbp") == row["hbp_sha256"]
        assert digest(case / f"runs/p{h}.run.toml") == row["deck_sha256"]
times = {
    int(h): float(sec)
    for h, sec, _ in (
        s.split() for s in (cal / "final/p100_t0/status").read_text().splitlines()
    )
}
assert set(times) == set(range(1, 602))


def hill(h):
    path = case / f"hills/{h}"
    log = case / f"{h}.log"
    deck = case / f"runs/p{h}.run.toml"
    old = work / "interrupted" / mode / str(time.time_ns())
    if path.exists() or log.exists():
        old.mkdir(parents=True)
        if path.exists():
            path.rename(old / path.name)
        if log.exists():
            log.rename(old / log.name)
        if (output / f"H{h}.hbp").exists():
            (output / f"H{h}.hbp").rename(old / f"H{h}.hbp")
    start = time.monotonic()
    with log.open("wb") as f:
        subprocess.run(
            [model, "hillslopes", path, deck, "--threads", "1"],
            cwd=case,
            stdout=f,
            stderr=f,
            check=True,
        )
    file = path / f"H{h}.hbp"
    os.link(file, output / file.name)
    return h, digest(deck), digest(file), round(time.monotonic() - start, 2)


print("resuming", mode, "from", len(done), flush=True)
failed = []
with (case / "passes.csv").open("a") as f, ThreadPoolExecutor(22) as pool:
    w = csv.writer(f, lineterminator="\n")
    tasks = {
        pool.submit(hill, h): h
        for h in sorted(set(times) - done, key=times.get, reverse=True)
    }
    for t in as_completed(tasks):
        try:
            row = t.result()
        except subprocess.CalledProcessError:
            print("failed", tasks[t], flush=True)
            failed.append(tasks[t])
            continue
        w.writerow(row)
        f.flush()
assert not failed, failed
print("routing", time.asctime(), flush=True)
with (case / "route.log").open("wb") as f:
    subprocess.run(
        [
            "/usr/bin/time",
            "-v",
            model,
            "watershed",
            "runs/width.toml",
            "out",
            "--threads",
            "16",
            "--pass-memory-mib",
            "4096",
        ],
        cwd=case,
        stdout=f,
        stderr=f,
        check=True,
    )
print("completed", time.asctime(), flush=True)
