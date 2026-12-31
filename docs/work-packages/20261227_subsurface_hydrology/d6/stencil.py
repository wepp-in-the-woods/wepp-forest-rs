"""Extend to a hill with matching three-column stencils in each basin."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from histories import start

if __name__ == "__main__":
    w = Path(sys.argv[1])
    jobs = [
        (w, "fine", b, h, m, a, 8, "standard" if m == "S" and a == "candidate" else a)
        for b, h in [("cedar", 101), ("blackwood", 401)]
        for m in "DS"
        for a in ["candidate", "legacy"]
    ]
    jobs.append((w, "clock", "blackwood", 401, "D", "candidate", 16))
    with ThreadPoolExecutor(len(jobs)) as pool:
        list(pool.map(lambda args: start(*args), jobs))
