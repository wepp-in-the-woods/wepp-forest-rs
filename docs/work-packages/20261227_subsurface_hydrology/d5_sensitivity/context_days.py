"""Check common forcing and antecedent storage on Cedar's strongest differences."""

import sys
from pathlib import Path

import pandas as pd
from exports import key, paths, read


def context(work):
    stats = pd.read_csv(work / "events.csv", dtype={"clock": str})
    focus = stats[
        (stats.basin == "cedar")
        & (stats.profile != "uniform")
        & (stats.period == "days")
        & (stats["sample"] == "either-10")
    ]
    dates = paths("cedar")
    for (label, k), group in focus.groupby(["profile", "clock"]):
        for n in (80, 160):
            name = key("cedar", label, k, n)
            x = pd.read_parquet(work / "cache" / name)
            w = read(
                work / name / "hills/1/interchange/H.wat.parquet",
                ["SoilWaterTotal", "ProfileWPStore", "Snow-Water", "frozwt", "RM"],
                dates,
            )
            stock = w["SoilWaterTotal"] - w["ProfileWPStore"]
            for r in group.itertuples():
                i = dates.get_loc(r.pct_date)
                opening = stock[i - 1].reshape(2, -1).mean(axis=1, dtype=float)
                closing = stock[i].reshape(2, -1).mean(axis=1, dtype=float)
                yield {
                    "profile": label,
                    "clock": k,
                    "n": n,
                    "field": r.field,
                    "date": r.pct_date,
                    "swe_min": w["Snow-Water"][i - 1].min(),
                    "swe_max": w["Snow-Water"][i - 1].max(),
                    "ice_max": w["frozwt"][i - 1].max(),
                    "supply_min": w["RM"][i].min(),
                    "supply_max": w["RM"][i].max(),
                    "upper_open": opening[0],
                    "lower_open": opening[1],
                    "open": x.stock.iloc[i - 1],
                    "upper_close": closing[0],
                    "lower_close": closing[1],
                    "close": x.stock.iloc[i],
                    "surface": x.surface.iloc[i],
                    "peak": x.peak.iloc[i],
                    "hour": x.hour.iloc[i],
                    "week": x.surface.iloc[i : i + 7].sum(),
                }


if __name__ == "__main__":
    work = Path(sys.argv[1])
    pd.DataFrame(context(work)).to_csv(
        work / "context.csv", index=False, float_format="%.12g"
    )
