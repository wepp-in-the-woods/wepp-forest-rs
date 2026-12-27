"""Reduce the four experimental histories and check stock and draw identities."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "roots"))
from extract import hill
from histories import cases


def reduce_runs(work, workers):
    jobs = [
        (work, b, f"{m}-{arm}", h) for b, _, m, arm, hills in cases() for h in hills
    ]
    with ProcessPoolExecutor(workers) as pool:
        list(pool.map(hill, jobs))
    print(len(jobs), "reduced")


if __name__ == "__main__":
    reduce_runs(Path(sys.argv[1]), int(sys.argv[2]))
