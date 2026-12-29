"""Check the ranking from the saved daily table and widen the window union."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd


def main(folder):
    loads = pd.read_csv(folder / "loads.csv", parse_dates=["date"], index_col="date")
    scores = pd.read_csv(folder / "sediment.csv", index_col="run")
    assert loads.index.equals(pd.date_range("1982-01-01", "1992-09-29"))
    event = loads.pop("event")
    storms = loads[event > 0].groupby(event).sum()
    assert len(storms) == 36
    outside = loads[event == 0].sum()
    rows = []
    for k, s in scores.iterrows():
        terms = [
            np.log(storms[k] / storms.observed).abs().mean(),
            abs(np.log(storms[k].sum() / storms.observed.sum())),
            abs(np.log(outside[k] / outside.observed)),
        ]
        np.testing.assert_allclose(np.mean(terms), s.objective, rtol=1e-10)
        for n in (0, 1, 3, 7):
            mask = (
                event.gt(0).rolling(2 * n + 1, center=True, min_periods=1).max().eq(1)
            )
            a, b = loads[mask].sum() / 1000, loads[~mask].sum() / 1000
            rows.append(
                {
                    "run": k,
                    "padding_days": n,
                    "days": int(mask.sum()),
                    "obs_t": a.observed,
                    "sim_t": a[k],
                    "obs_other_t": b.observed,
                    "sim_other_t": b[k],
                    "obs_share_pct": 100 * a.observed / (a.observed + b.observed),
                    "sim_share_pct": 100 * a[k] / (a[k] + b[k]),
                }
            )
    pd.DataFrame(rows).to_csv(folder / "timing.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
