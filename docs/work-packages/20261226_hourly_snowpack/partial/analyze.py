"""Apply the frozen N5 summaries. Compare each new treatment to active as well."""

import sys
from pathlib import Path

import pandas as pd
from panel import ARMS, IDS, N5

# isort: split
# panel adds the archived storage and conductivity studies to the import path.
import results
from results import flights, summary


def common(work, out):
    centers = pd.read_csv(N5 / "centers.csv", parse_dates=["date"])
    rows = []
    for basin in IDS:
        days = centers.loc[
            (centers.basin == basin)
            & (centers.pool == ("validation" if basin == "cedar" else "all")),
            "date",
        ]
        assert len(days) == 50
        for mode in "DS":
            prefix = work / "daily" / basin
            ref = pd.read_parquet(prefix / f"{mode}-active/land.parquet")
            for arm in ARMS:
                x = pd.read_parquet(prefix / f"{mode}-{arm}/land.parquet")
                delta = x.delivery - ref.delivery
                day = delta.abs().idxmax()
                windows = [
                    pd.date_range(d - pd.Timedelta(days=3), periods=7) for d in days
                ]
                moves = [
                    (x.delivery.loc[w].idxmax() - ref.delivery.loc[w].idxmax()).days
                    for w in windows
                ]
                seven = [delta.loc[w].sum() for w in windows]
                gap = x.land_remainder.iloc[1:]
                rows.append(
                    {
                        "basin": basin,
                        "mode": mode,
                        "arm": arm,
                        "largest_day": day.date(),
                        "active": ref.delivery[day],
                        "treatment": x.delivery[day],
                        "delta": delta[day],
                        "total_delta": delta.sum(),
                        "max_precip_change": (x.precip - ref.precip).abs().max(),
                        "shifts": sum(bool(m) for m in moves),
                        "min_shift": min(moves),
                        "max_shift": max(moves),
                        "min_seven": min(seven),
                        "max_seven": max(seven),
                        "mean_seven": sum(seven) / len(seven),
                        "max_daily_remainder": gap.abs().max(),
                        "sum_remainder": gap.sum(),
                        "max_snowfall_change": (x.snow - ref.snow).abs().max(),
                        "max_swe_change": (x.swe - ref.swe).abs().max(),
                    }
                )
    summary.save(out, "against-active", rows)


if __name__ == "__main__":
    terrain, work, out = map(Path, sys.argv[1:])
    results.ARMS = summary.ARMS = flights.ARMS = ["archive", "active", "listed", *ARMS]
    summary.REF.update(
        listed="active", partial="listed", water="partial", pores="water"
    )
    summary.DATES["cedar"] = [*summary.DATES["cedar"], "1991-12-06"]
    summary.summarize(work, out)
    flights.sample(terrain, work, out)
    results.seasons(work, out)
    common(work, out)
