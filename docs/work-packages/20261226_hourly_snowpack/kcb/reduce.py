"""Reduce completed new histories, keeping archived controls read-only."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "roots"))
from extract import hill
from replay import LEVELS, cases


def reduce_runs(work, workers):
    jobs = [
        (work, b, f"{mode}-{soil}-{level}", h)
        for b, soil, mode, level, ids in cases()
        if level != LEVELS[b][0]
        for h in ids
    ]
    with ProcessPoolExecutor(workers) as pool:
        list(pool.map(hill, jobs))
    print(len(jobs), "reduced")


if __name__ == "__main__":
    reduce_runs(Path(sys.argv[1]), int(sys.argv[2]))
