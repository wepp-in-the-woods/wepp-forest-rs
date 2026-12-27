"""An exact recession into one lateral outlet above a full, closed lower cell."""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from column import step


def solve(out):
    # Synthetic capacities and rates in m and h, chosen for a closed-form test.
    # The lower cell cannot gain water or drain in either direction.
    cap = np.array([0.10, 0.10])
    threshold = np.array([0.04, 0.04])
    lateral = np.array([0.002, 0.0])
    rate = lateral[0] / (cap[0] - threshold[0])
    rows = []
    for start in [threshold[0], 0.05, cap[0]]:
        reference = -(start - threshold[0]) * math.expm1(-rate)
        for vertical in [0.0, 0.01, 0.1]:
            r = {
                "fc": np.array([0.02, 0.02]),
                "cap": cap,
                "th": threshold,
                "full": lateral,
                "input": np.zeros(2),
                "sink": np.zeros(2),
                "k": np.array([vertical, 0.0]),
                "hk": np.ones(2),
            }
            for arm in ["open", "joint", "room"]:
                for n in [1, 2, 4, 12, 60, 120]:
                    stock = np.array([start, cap[1]])
                    down = up = side = 0.0
                    for _ in range(n):
                        x = step(stock, r, arm, n)
                        side += x["draw"].sum()
                        down += x["down"][0]
                        up += x["up"][1]
                        stock = x["close"]
                    if arm != "joint":
                        expected = (start - threshold[0]) * (1 - (1 - rate / n) ** n)
                        assert abs(side - expected) < 1e-13
                    if arm == "room":
                        assert down == up == 0.0
                    if (
                        arm == "joint"
                        and n == 1
                        and start == cap[0]
                        and vertical == 0.1
                    ):
                        assert abs(side - 0.002 * 0.06 / 0.102) < 1e-14
                    assert (
                        abs(down - up) < 1e-13 and abs(stock[0] + side - start) < 1e-13
                    )
                    rows.append(
                        {
                            "start": 1000 * start,
                            "kv": vertical * 1000,
                            "arm": arm,
                            "steps": n,
                            "down": 1000 * down,
                            "up": 1000 * up,
                            "analytic": 1000 * reference,
                            "side": 1000 * side,
                            "error": 1000 * (side - reference),
                        }
                    )
    pd.DataFrame(rows).to_csv(out / "benchmark.csv", index=False, float_format="%.11g")


if __name__ == "__main__":
    solve(Path(sys.argv[1]))
