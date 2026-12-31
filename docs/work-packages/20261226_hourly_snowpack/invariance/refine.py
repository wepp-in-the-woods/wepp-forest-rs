"""Apply the original spacing study's root, surface and water balance checks at 1 m."""

import sys
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spacing"))
from budgets import reduce_one
from planes import ARMS, BASINS


def main(work):
    jobs = [(work, b, m, a, 80) for b, m, a in product(BASINS, "DS", ARMS)]
    with ProcessPoolExecutor(4) as pool:
        results = list(pool.map(reduce_one, jobs))
    for i, name in enumerate(["annual", "audit", "events"]):
        rows = [row for r in results for row in ([r[i]] if i < 2 else r[i])]
        pd.DataFrame(rows).to_csv(
            work / f"{name}.csv", index=False, float_format="%.10g"
        )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
