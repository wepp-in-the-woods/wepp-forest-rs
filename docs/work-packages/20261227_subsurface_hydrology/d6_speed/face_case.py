"""Separate scientific check on source hills containing three or more OFEs."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import Empty, SimpleQueue

from repeat import CHECKS
from run_speed import TABLE, panel, run


def hills():
    with (TABLE / "panel.csv").open() as f:
        has_stencil = {
            (row["basin"], int(row["hill"]))
            for row in csv.DictReader(f)
            if int(row["ofes"]) >= 3
        }
    return [pair for pair in panel() if pair in has_stencil]


def trial(root):
    reserved = {
        int((root / "panel0" / b / str(h) / "D/base/core").read_text()) // 3
        for b, h in CHECKS
    }
    cores = [i for i in range(24) if i // 3 not in reserved]
    work = SimpleQueue()
    for pair in hills():
        work.put(pair)

    def worker(core):
        while True:
            try:
                b, h = work.get_nowait()
            except Empty:
                return
            run(root, "discharge", b, h, "resume", core, False)

    with ThreadPoolExecutor(len(cores)) as pool:
        list(pool.map(worker, cores))


if __name__ == "__main__":
    trial(Path(sys.argv[1]).resolve())
