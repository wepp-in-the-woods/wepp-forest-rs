"""Manual paired controls, restricted to hills that completed in the unmodified 1.3.3 job."""

import argparse
import csv
import hashlib
import shutil
import subprocess
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(h):
    deck = runs / f"p{h}.run.toml"
    flag = "distributed_hydrology = true\n"
    s = deck.read_text()
    assert s.startswith(flag)
    deck.write_text(s[len(flag) :])
    folder = work / "hills" / str(h)
    with (work / f"{h}.log").open("wb") as log:
        x = subprocess.run(
            [model, "hillslopes", folder, deck, "--threads", "1"],
            check=False,
            cwd=work,
            stderr=log,
            stdout=log,
        )
        y = subprocess.run(
            [release, "write-pass", deck],
            check=False,
            cwd=work,
            stderr=log,
            stdout=subprocess.PIPE,
        )
    first = digest(folder / f"H{h}.hbp") if not x.returncode else "failed"
    second = hashlib.sha256(y.stdout).hexdigest() if not y.returncode else "failed"
    return h, digest(deck), first, second


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("capture", type=Path)
    ap.add_argument("release", type=Path)
    ap.add_argument("work", type=Path)
    ap.add_argument("--workers", type=int, default=12)
    args = ap.parse_args()
    work = args.work.resolve()
    model = args.capture.resolve() / "final/model"
    release = args.release.resolve()
    assert (
        digest(model)
        == "228663fb24cc7c6fbcf7296d26f1a13cfbb6c949ff8346af2247d6d7cdb41ccc"
    )
    assert (
        digest(release)
        == "b148cfc7defb2c74573d360687cbb044a57fc1f727230af7b16ccef270c7772c"
    )
    with (Path(__file__).resolve().parent.parent / "standard-pilot.csv").open() as f:
        held = {
            int(r["hill"])
            for r in csv.DictReader(f)
            if r["outcome"] == "export_without_flow"
        }
    base = model.parent / "p100_t0"
    work.mkdir()
    (work / "hills").mkdir()
    runs = work / "runs"
    shutil.copytree(base / "runs", runs)
    jobs = sorted(
        (v.split() for v in (base / "status").read_text().splitlines()),
        key=lambda v: -float(v[1]),
    )
    ids = [int(row[0]) for row in jobs if int(row[0]) not in held]
    assert len(ids) == len(set(ids)) == 590
    with ThreadPoolExecutor(args.workers) as pool, (work / "paired.csv").open("w") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["hill", "deck_sha256", "standard_hbp_sha256", "release_hbp_sha256"])
        for row in pool.map(run, ids):
            w.writerow(row)
            f.flush()
