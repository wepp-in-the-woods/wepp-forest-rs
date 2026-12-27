"""Apply the established spacing and source-soil checks to the new histories."""

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from run import HERE, HILLS

sys.path.insert(0, str(HERE.parent / "spacing"))
from budgets import reduce_one
from extract import hill

sys.path.insert(0, str(HERE.parent / "invariance"))
from gradient import strips


def reduce(task):
    work, b, h, n = task
    if h != 1:
        hill((work / "field", b, "D-room", h))
        return []
    reduce_one((work, b, "D", "room", n))
    return strips((work, b, "D", n))


def main(work):
    tasks = [(work, b, 1, n) for b in HILLS for n in (20, 40)]
    tasks.extend((work, b, h, None) for b, hills in HILLS.items() for h in hills)
    with ProcessPoolExecutor(6) as pool:
        rows = [row for group in pool.map(reduce, tasks) for row in group]
    pd.DataFrame(rows).to_csv(work / "gradient.csv", index=False, float_format="%.10g")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
