"""Repeat the first increment on the three original cores in rotation."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run import CASES, output, run


def confirm(root):
    arms = ["base", "fast", "2"]
    with ThreadPoolExecutor(12) as pool:
        for offset in (1, 2):
            futures = []
            for b, h in CASES:
                original = root / "full1" / b / str(h) / "D"
                cores = [int((original / a / "core").read_text()) for a in arms]
                for j, a in enumerate(arms):
                    core = cores[(j + offset) % 3]
                    job = pool.submit(run, root, f"repeat{offset}", b, h, a, core)
                    futures.append((job, original / a))
            for job, path in futures:
                assert job.result() == output(path)


if __name__ == "__main__":
    confirm(Path(sys.argv[1]).resolve())
