"""Independent untimed histories. Keep the timing lane separate."""

import concurrent.futures
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "20261221_hydrology_architecture")
)
from bench import execute

w = Path(sys.argv[1]).resolve()
modes = sys.argv[2:]


def run(args):
    i, m = args
    path = w / "hist" / str(i) / m
    res = execute(w, path, i, m)
    print(i, m, *res, flush=True)
    assert res[-1], path


with concurrent.futures.ThreadPoolExecutor(10) as pool:
    list(
        pool.map(
            run,
            [(i, m) for m in modes for i in (485, 1143, 459, 1641, 1617, 1660, 1, 925)],
        )
    )
