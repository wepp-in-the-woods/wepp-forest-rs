"""D5 fixed-input replays with original calendars, fields and audits."""

import ctypes
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

OLD = Path(__file__).resolve().parents[1] / "d5_spatial"
sys.path.insert(0, str(OLD))
from isolate import get, one, save


def run(task):
    path, n, repeat, methods = task
    kernel = ctypes.CDLL(str(path / "replay.so")).replay
    kernel.argtypes = (
        [ctypes.c_void_p] * 2 + [ctypes.c_size_t] * 3 + [ctypes.c_uint] * 2
    )
    kernel.restype = None
    archive = get(path.parent, 80)
    rows = []
    for method in methods:
        for start, mode in [
            (15, 3),
            (15, 0),
            (15, 4),
            (15, 1),
            (15, 2),
            (0, 3),
            (28, 3),
            (31, 3),
        ]:
            if repeat and (start, mode) != (15, 3):
                continue
            clocks = [8]
            if (start, mode) == (15, 3) and not repeat:
                clocks = [8, 16, 32, 60, 120]
            for steps in clocks:
                sample = list(one(kernel, archive, 80, n, start, mode, method, steps))
                rows.extend(sample)
    return rows


def main(path):
    jobs = [
        (path, n, repeat, methods)
        for repeat in (False, True)
        for n in [40, 80, 160, 320, 640]
        for methods in ([(0,), (1,)] if n == 640 and not repeat else [(0, 1)])
    ]
    with ProcessPoolExecutor(7) as pool:
        results = list(pool.map(run, jobs))
    save(path, "matched", [row for case in results[:-5] for row in case])
    save(path, "repeat", [row for case in results[-5:] for row in case])

    compare(path)


def compare(path):
    def frame(file):
        keys = ["n", "start", "mode", "limited", "steps", "window"]
        return (
            pd.read_csv(file)
            .query("source==80 and entry=='own'")
            .drop(columns=["elapsed"])
            .set_index(keys)
            .sort_index()
        )

    actual = frame(path / "matched.csv")
    previous = frame(OLD / "matched.csv")
    # The previous matrix includes additional isolation modes on Dec 1
    # and Dec 29. The matching-date sensitivity here uses SWU only.
    previous = (
        previous.reset_index()
        .query('limited==0 and (start=="1996-12-16" or mode==3)')
        .drop_duplicates()
        .set_index(actual.index.names)
        .sort_index()
    )
    assert previous.index.is_unique and len(previous) == 76
    again = frame(path / "repeat.csv")
    for check in [previous, again]:
        pd.testing.assert_frame_equal(actual.loc[check.index], check, check_exact=True)
        print("exact rows", len(check))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
