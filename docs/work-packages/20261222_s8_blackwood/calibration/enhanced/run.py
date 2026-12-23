"""Manual Blackwood event forks on the calibrated 46-year decks."""

import argparse
import concurrent.futures as cf
import subprocess
import time
from datetime import date, timedelta
from pathlib import Path

EVENTS = {
    "jan97": date(1997, 1, 1),
    "dec05": date(2005, 12, 31),
    "apr18": date(2018, 4, 7),
}
FACTORS = (1, 10, 20, 60)


def days(center):
    for off in range(-3, 4):
        d = center + timedelta(days=off)
        yield d.year, d.timetuple().tm_yday


def run(h):
    work = root / f"work/H{h}"
    work.mkdir(parents=True, exist_ok=True)
    if (work / "successful").exists():
        return
    print(time.ctime(), "started", h, flush=True)
    with (work / "trace.log").open("w") as log:
        completed = subprocess.run(
            [root / "probe", "write-pass", deck / f"runs/p{h}.run.toml"],
            cwd=work,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=log,
        )
    trace = (work / "trace.log").read_text().splitlines()
    errors = [
        s
        for s in trace
        if not s.startswith(
            ("distributed=", "balance=", "SET ", "BRANCH ", "RESTARTS ")
        )
    ]
    ok = (
        completed.returncode == 0
        and not errors
        and sum(s.startswith("balance=") for s in trace) == 60
    )
    for c in EVENTS.values():
        for f in FACTORS:
            for y, j in days(c):
                ok &= (work / f"f{f}_{y}_{j}.bin").exists()
            ok &= (work / f"done_{y}_{f}").exists()
    if ok:
        (work / "successful").write_text("ok")
    print(
        time.ctime(), "done" if ok else "failed", h, str(errors[:2])[:280], flush=True
    )
    return not ok


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("ids", type=int, nargs="*")
    parser.add_argument("--workers", type=int, default=1)
    args = parser.parse_args()
    cal = args.capture.resolve()
    root = cal / "enhanced"
    deck = cal / "final/p120_t15"
    order = sorted(
        (line.split() for line in (deck / "status").read_text().splitlines()),
        key=lambda t: -float(t[1]),
    )
    jobs = args.ids or [int(t[0]) for t in order]
    with cf.ThreadPoolExecutor(args.workers) as pool:
        errors = sum(bool(x) for x in pool.map(run, jobs))
    print(time.ctime(), "finished", len(jobs), "failures", errors)
    raise SystemExit(int(errors > 0))
