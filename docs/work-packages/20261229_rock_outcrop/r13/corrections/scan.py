"""Rescan the archived R13 stocks with only the affected hill replaced."""

import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq

x = Path(os.environ["X"])
z = Path(os.environ["Z"])
assert __debug__


def scan(job):
    case, i = job
    d = x / case / str(i)
    if case in ("C", "F") and i == 333:
        assert d.samefile(x / "C" / "333")
        revised = z / "recheck/new-C/333"
        assert (d / "ok").read_text() == (revised / "ok").read_text()
        d = revised
    table = pq.read_table(
        d / "output/interchange/H.wat.parquet", columns=["frozwt"], use_threads=False
    )
    frozen = table["frozwt"].to_numpy()
    assert np.isfinite(frozen).all() and frozen.min() >= 0, job
    return len(frozen)


with ThreadPoolExecutor(6) as pool:
    for case in "ACF":
        n = sum(pool.map(scan, [(case, i) for i in range(1, 602)]))
        assert n == 39232670
        print(case, n)
