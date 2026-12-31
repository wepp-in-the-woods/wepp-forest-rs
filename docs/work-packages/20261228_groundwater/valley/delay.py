"""Bound the delay attributable to linear transmission in an unfilled network."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from patterns import save


def main(root):
    x = pd.read_csv(root / "reaches.csv")
    weights = x.hill_m3.to_numpy()
    n = len(x)

    def wmean(x):
        return np.average(x, weights=weights)

    def quant(x, p):
        order = np.argsort(x)
        return x[order[np.searchsorted(np.cumsum(weights[order]), p * weights.sum())]]

    rows = []
    for slope in ["center", "local"]:
        for mobility in [0, 10, 100, 1000]:
            k = mobility * x[slope].to_numpy() / x.length_m.to_numpy()
            decay = 1 / 30 + k
            sent = k / decay
            duration = 1 / decay
            prob = sent.copy()
            blocked = k == 0
            distance = x.remaining_m.to_numpy()
            exit_distance = (1 - sent) * distance
            for j in reversed(range(n - 1)):
                nxt = x.downstream.iloc[j] - 1
                duration[j] += sent[j] * duration[nxt]
                prob[j] *= prob[nxt]
                blocked[j] |= blocked[nxt]
                exit_distance[j] += sent[j] * exit_distance[nxt]
            # A spatially uniform spring hazard acts everywhere until the final exit.
            np.testing.assert_allclose(
                duration, 30 * (1 - prob), rtol=1e-12, atol=1e-12
            )
            rows.append(
                {
                    "slope": slope,
                    "mobility": mobility,
                    "days_to_stream": wmean(duration),
                    "mouth_pct": 100 * wmean(prob),
                    "remaining_after_m": wmean(exit_distance),
                    "path_has_zero_rate_pct": 100 * wmean(blocked),
                    "median_length_m": quant(distance, 0.5),
                    "median_links": quant(x.links.to_numpy(), 0.5),
                    "median_drop_m": quant(x.drop_m.to_numpy(), 0.5),
                }
            )
    save(pd.DataFrame(rows), root / "delay.csv")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
