"""Aggregate the three fresh hillslope histories on the same calendar."""

import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
import pandas as pd
from verify import dest, native, rust, work

# isort: split
from extract import COLUMNS, DATES, read
from study import FACT, PASS, SITES

names = {"F": work, "S": rust / "standard", "D": rust / "distributed"}


def subset(job):
    name, hills = job
    total = np.zeros((len(DATES), len(COLUMNS)))
    for h in hills:
        data, area = read(names[name], h, "native" if name == "F" else "s7")
        assert len(area) == SITES.at[h, "size"]
        # Preserve the S11 Forest versus Rust area check (0.1 m² per OFE).
        assert abs(area.sum() - SITES.at[h, "sum"]) <= len(area) * 0.1
        total += data
    return total


def aggregate(name):
    if name == "F":
        link = work / "260430"
        if not link.exists():
            link.symlink_to(native)
        assert link.resolve() == native
    ids = range(1, 602)
    # Sum in a fixed order regardless of process completion order.
    jobs = [(name, ids[i : i + 10]) for i in range(0, len(ids), 10)]
    total = np.zeros((len(DATES), len(COLUMNS)))
    with ProcessPoolExecutor(4) as pool:
        for values in pool.map(subset, jobs):
            total += values
    assert np.isfinite(total).all()
    t = pd.DataFrame(total / FACT, index=DATES, columns=COLUMNS)
    t["delivery"] = t[PASS].sum(axis=1)
    t.to_csv(work / (name + ".csv"), index_label="date")
    print(name, "water checked", len(t), "days", flush=True)


def summarize():
    rows = []
    for name in names:
        t = pd.read_csv(work / (name + ".csv"), index_col="date", parse_dates=["date"])
        assert t.index.equals(DATES)
        for label, days in [
            ("Apr-Jul", range(4, 8)),
            ("Nov-Dec", [11, 12]),
            ("year", range(1, 13)),
        ]:
            data = t[(t.index.year >= 1982) & t.index.month.isin(days)]
            z = data.groupby(data.index.year)
            amounts = z[
                [
                    "precip",
                    "liquid",
                    "surface",
                    "lateral",
                    "tile",
                    "base",
                    "delivery",
                    "et",
                    "deep",
                ]
            ].sum()
            opening = (
                t.shift()
                .loc[data.index]
                .groupby(data.index.year)[["soil", "swe"]]
                .first()
            )
            closing = z[["soil", "swe"]].last()
            assert len(amounts) == 44
            rows.append(
                dict(
                    model=name,
                    period=label,
                    **amounts.mean(),
                    **opening.mean().add_prefix("opening_"),
                    **closing.mean().add_prefix("closing_"),
                )
            )
    pd.DataFrame(rows).to_csv(dest / "water.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    for name in sys.argv[1:] or names:
        aggregate(name)
    if not sys.argv[1:]:
        summarize()
