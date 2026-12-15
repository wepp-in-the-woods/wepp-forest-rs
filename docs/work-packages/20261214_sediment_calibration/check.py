"""Independently reconstruct event bounds and sediment scores from the daily files."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
events = pd.read_csv(root / "events.csv", parse_dates=["start", "end"])
scores = pd.read_csv(root / "scores.csv")
for site, expected in [(10336660, 36), (14139800, 29)]:
    d = pd.read_csv(
        root / f"{site}.csv", index_col="date", parse_dates=["date"]
    ).dropna(subset=["obs_sed"])
    high = d.index[d.obs_sed >= np.percentile(d.obs_sed, 95)]
    days = sorted(
        {t + pd.Timedelta(days=j) for t in high for j in [-1, 0, 1]} & set(d.index)
    )
    blocks = np.split(
        np.array(days),
        [i for i in range(1, len(days)) if (days[i] - days[i - 1]).days > 1],
    )
    assert len(blocks) == expected
    for name, key in [
        ("baseline", "current"),
        ("hydrology", "flowfit"),
        ("calibrated", "calibrated"),
        ("shear_only", "shearfit"),
    ]:
        rows = events[(events.trial == name) & (events.site == site)]
        for r, b in zip(rows.itertuples(), blocks, strict=True):
            assert b[0] == r.start and b[-1] == r.end
            g = d.loc[b]
            assert len(b) == r.days and g.period.eq(r.period).all()
            y, x = g.obs_sed.sum(), g[key + "_sed"].sum()
            assert (abs(x - y) <= y / 2) == r.hit
            # Archived daily and event masses use 12 significant digits.
            np.testing.assert_allclose(
                [x, y], [r.simulated_kg, r.observed_kg], rtol=1e-11, atol=0
            )
        for period in ["fit", "test"]:
            s = scores[
                (scores.site == site)
                & (scores.trial == name)
                & (scores.period == period)
            ].iloc[0]
            e = rows[rows.period == period]
            assert s.events == len(e) and e.hit.sum() == s.hits
            assert s.events == s.low + s.hits + s.high
print("Verified all 65 event windows and four paired predictions per event")
