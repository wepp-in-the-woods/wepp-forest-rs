"""Manual 46-year paired Blackwood replay from the frozen S8 control."""

import argparse
import csv
import os
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from standard import digest


def run(h):
    deck = case / f"runs/p{h}.run.toml"
    if args.mode == "standard":
        flag = "distributed_hydrology = true\n"
        text = deck.read_text()
        assert text.startswith(flag)
        deck.write_text(text[len(flag) :])
    folder = case / f"hills/{h}"
    start = time.monotonic()
    with (case / f"{h}.log").open("wb") as log:
        subprocess.run(
            [model, "hillslopes", folder, deck, "--threads", "1"],
            cwd=case,
            stdout=log,
            stderr=log,
            check=True,
        )
    path = folder / f"H{h}.hbp"
    os.link(path, case / "output" / path.name)
    return h, digest(deck), digest(path), round(time.monotonic() - start, 2)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("base", type=Path)
    ap.add_argument("work", type=Path)
    ap.add_argument("mode", choices=["standard", "distributed"])
    ap.add_argument("--workers", type=int, default=24)
    ap.add_argument("--threads", type=int, default=12)
    args = ap.parse_args()
    model = args.work.resolve() / "model"
    case = model.parent / args.mode
    case.mkdir()
    (case / "output").mkdir()
    (case / "hills").mkdir()
    (case / "model.sha256").write_text(digest(model) + "\n")
    shutil.copytree(args.base / "runs", case / "runs")
    times = {
        int(k): float(v)
        for k, v, _ in (
            line.split() for line in (args.base / "status").read_text().splitlines()
        )
    }
    assert set(times) == set(range(1, 602))
    with (
        (case / "passes.csv").open("w") as out,
        ThreadPoolExecutor(args.workers) as pool,
    ):
        writer = csv.writer(out, lineterminator="\n")
        writer.writerow(["hill", "deck_sha256", "hbp_sha256", "seconds"])
        jobs = [pool.submit(run, h) for h in sorted(times, key=times.get, reverse=True)]
        for job in as_completed(jobs):
            writer.writerow(job.result())
            out.flush()
    print("routing", case, flush=True)
    with (case / "route.log").open("wb") as log:
        subprocess.run(
            [
                "/usr/bin/time",
                "-v",
                model,
                "watershed",
                "runs/width.toml",
                "out",
                "--threads",
                str(args.threads),
                "--pass-memory-mib",
                "4096",
            ],
            cwd=case,
            stdout=log,
            stderr=log,
            check=True,
        )
    print("completed", case, flush=True)
