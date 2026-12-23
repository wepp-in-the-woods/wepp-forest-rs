"""Replay each P25 hill once, with independent four-day branches at each flood."""

import csv
import hashlib
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from schedule import events, here

w, archive = map(Path, sys.argv[1:3])
rows = list(
    csv.DictReader((here.parent / "lateral/availability/passes-P25.csv").open())
)


def run(row):
    h = int(row["hill"])
    folder = w / "work" / str(h)
    folder.mkdir()
    deck = archive / f"runs/p{h}.run.toml"
    assert hashlib.sha256(deck.read_bytes()).hexdigest() == row["deck_sha256"]
    start = time.monotonic()
    with (folder / "trace").open("wb") as log:
        subprocess.run(
            [w / "hill", "write-pass", deck],
            cwd=folder,
            stdout=subprocess.DEVNULL,
            stderr=log,
            check=True,
        )
    for event in events:
        for m in range(1, 4):
            assert (folder / f"done_{event}_{m}").exists()
            for day in range(4):
                assert (folder / f"{event}_{m}_{day}.bin").stat().st_size > 0
    return time.monotonic() - start


(w / "work").mkdir()
with ThreadPoolExecutor(max_workers=int(sys.argv[3])) as pool:
    tasks = {
        pool.submit(run, r): r["hill"]
        for r in sorted(rows, key=lambda r: -float(r["seconds"]))
    }
    failed = []
    for i, f in enumerate(as_completed(tasks), 1):
        try:
            print(i, tasks[f], round(f.result(), 3), flush=True)
        except (OSError, AssertionError, subprocess.CalledProcessError) as e:
            print("FAILED", tasks[f], repr(e), flush=True)
            failed.append(tasks[f])
    assert not failed, failed
