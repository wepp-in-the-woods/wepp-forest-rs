"""Record full-history outlet totals and largest daily changes from the paired runs."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

root = Path(sys.argv[1])
days = pd.date_range("1980-01-01", "2025-12-31")
rows = []
for hill in (350, 547, 548, 549, 581):
    pair = []
    for i in (0, 1):
        p = root / f"runs/{i}/{hill}/output/interchange/H{hill}.recharge.parquet"
        daily = pd.read_parquet(p)
        assert pd.DatetimeIndex(daily.date).equals(days)
        mass = np.stack(daily.class_kg)
        assert np.isfinite(mass).all() and mass.min() >= 0
        np.testing.assert_allclose(
            mass.sum(axis=1), daily.sediment_kg, atol=1e-8, rtol=1e-9
        )
        pair.append(daily)
    for key in ("surface_m3", "lateral_m3", "bottom_drainage_m3", "sediment_kg"):
        a, b = [t[key].to_numpy() for t in pair]
        j = np.abs(b - a).argmax()
        rows.append(
            {
                "hill": hill,
                "quantity": key,
                "hourly_total": a.sum(),
                "adopted_total": b.sum(),
                "date": days[j].date(),
                "julian": days[j].day_of_year,
                "hourly_day": a[j],
                "adopted_day": b[j],
            }
        )
pd.DataFrame(rows).to_csv(root / "changes.csv", index=False)
