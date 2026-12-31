"""Apply the existing matched delivery, flood-window and ASO analyses to profile depth."""

import sys
from pathlib import Path

import pandas as pd
from replay import HERE, IDS

sys.path.insert(0, str(HERE.parent / "conductivity"))
import flights
import summary

ARMS = ["archive", "active", "listed"]


def seasons(work, out):
    rows = []
    for b in IDS:
        for mode in ["D", "S"]:
            for arm in ARMS:
                x = pd.read_parquet(
                    work / "daily" / b / (mode + "-" + arm) / "land.parquet"
                )
                last = 2002 if b == "cedar" else 2025
                for year in range(1982, last + 1):
                    for start, stop, name in [
                        ("01-01", "12-31", "year"),
                        ("07-01", "09-30", "summer"),
                        ("10-01", "11-30", "autumn"),
                    ]:
                        y = x.loc[f"{year}-{start}" : f"{year}-{stop}"]
                        initial = x.loc[y.index[0] - pd.Timedelta(days=1)]
                        row = {
                            "basin": b,
                            "mode": mode,
                            "arm": arm,
                            "year": year,
                            "period": name,
                            "opening_soil": initial.soil,
                            "closing_soil": y.soil.iloc[-1],
                            "opening_swe": initial.swe,
                            "closing_swe": y.swe.iloc[-1],
                        }
                        row.update(y[summary.TOTALS].sum().to_dict())
                        rows.append(row)
    df = pd.DataFrame(rows)
    df["sample"] = "full"
    df.loc[(df.basin == "cedar") & (df.year < 1995), "sample"] = "fit"
    df.loc[(df.basin == "cedar") & (df.year >= 1995), "sample"] = "validation"
    df.groupby(["basin", "sample", "mode", "arm", "period"], as_index=False).mean(
        numeric_only=True
    ).drop(columns="year").to_csv(
        out / "windows.csv", index=False, float_format="%.10g"
    )


if __name__ == "__main__":
    terrain, work, out = map(Path, sys.argv[1:])
    summary.ARMS = flights.ARMS = ARMS
    summary.REF["listed"] = "active"
    # Largest daily change identified after inspection of the entire panel.
    summary.DATES["cedar"] = [*summary.DATES["cedar"], "1991-12-06"]
    summary.summarize(work, out)
    flights.sample(terrain, work, out)
    seasons(work, out)
