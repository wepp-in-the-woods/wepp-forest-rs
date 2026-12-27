"""Conditional December 16 substitutions on the 0.5 m grid. Preserve the debit by layer."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from midmonth import inspect_case, launch

# Layer edges in mm. Include parents and their children to expose interactions.
EDGES = [0, 100, 200, 400, 600, 800, 970]
BANDS = [(0, 400), (400, 970), (0, 200), (200, 400), (400, 600), (600, 970)]


def one(task):
    root, lo, hi, report = task
    name = f"depth-{lo}-{hi}"
    case = root / "midmonth" / name
    full = np.loadtxt(case.parent / "160-80/stocks").reshape(160, 6, 2)
    same = np.loadtxt(case.parent / "160-160/stocks").reshape(160, 6, 2)
    assert np.array_equal(full[:, :, 0], same[:, :, 0])
    use = slice(EDGES.index(lo), EDGES.index(hi))
    same[:, use, 1] = full[:, use, 1]
    if report:
        np.testing.assert_array_equal(np.loadtxt(case / "stocks"), same.reshape(-1, 2))
        return {"from_mm": lo, "to_mm": hi, **inspect_case(root, 160, 80, name)}
    case.mkdir()
    np.savetxt(case / "stocks", same.reshape(-1, 2), fmt="%.17g")
    launch(
        root / "midmonth",
        case,
        "0.5 8 integrated",
        root / "integrated/0.5-8/blackwood/D-room-160",
    )


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    report = len(sys.argv) > 2
    with ThreadPoolExecutor(3 if report else len(BANDS)) as pool:
        rows = list(pool.map(one, [(root, lo, hi, report) for lo, hi in BANDS]))
    if report:
        pd.DataFrame(rows).to_csv(root / "depth.csv", index=False, float_format="%.12g")
