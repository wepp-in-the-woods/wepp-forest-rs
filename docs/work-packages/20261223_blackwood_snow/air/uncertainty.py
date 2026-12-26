"""Paired resampling of the same winters at all four Blackwood stations."""

import numpy as np
import pandas as pd
from pathlib import Path

HERE = Path(__file__).resolve().parent


def differences(data):
    # Keep the same 43 year draws across sites, phases and measures.
    years = np.arange(1983, 2026)
    draws = np.random.default_rng(20261225).integers(len(years), size=(10000, len(years)))
    days = np.where(years % 4 == 0, 366, 365)  # 2000 is a leap year.
    for phase in ["rst", "hp"]:
        for key in ["mae_mm", "rise_mae_mm", "fall_mae_mm"]:
            pairs = data.pivot(index=["site", "year"], columns="case", values=key)
            delta = pairs[phase + "-embedded"] - pairs[phase + "-daily"]
            assert len(delta) == 4 * len(years) and delta.notna().all()
            values = delta.groupby("year").mean().loc[years].to_numpy()
            weights = days if key == "mae_mm" else np.ones_like(days)
            samples = np.average(values[draws], weights=weights[draws], axis=1)
            low, high = np.quantile(samples, [0.025, 0.975])
            yield dict(
                phase=phase, metric=key, hourly_lower_site_years=(delta < 0).sum(),
                hourly_lower_years=(values < 0).sum(),
                change=np.average(values, weights=weights), low=low, high=high,
            )


if __name__ == "__main__":
    data = pd.read_csv(HERE / "years.csv")
    pd.DataFrame(differences(data[data["mode"] == "D"])).to_csv(
        HERE / "changes.csv", index=False, float_format="%.6f"
    )
