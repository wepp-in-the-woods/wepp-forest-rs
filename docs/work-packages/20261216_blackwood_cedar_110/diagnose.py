"""Compare area-weighted Blackwood states with discharge and fixed gauge windows."""

import sys
from pathlib import Path

import pandas as pd
from compare import dated

root, dest = (Path(p) for p in sys.argv[1:3])
windows = [
    ("1982-10-23", "1982-10-28"),
    ("1984-07-01", "1984-07-10"),
    ("1986-02-14", "1986-02-20"),
    ("1986-03-06", "1986-03-11"),
    ("1989-10-22", "1989-10-25"),
    ("1991-05-27", "1991-06-17"),
]
daily = dated(root / "black-daily.csv")
flows = pd.read_csv(dest / "flow.csv")
rows = []
for case in flows[flows.site.eq("black")].case.unique():
    hill = root / "runs/black" / case / "hills.csv"
    states = dated(hill) if hill.exists() else None
    if states is not None:
        assert states.index.equals(daily.index)
    for start, end in windows:
        part = daily.loc[start:end]
        row = {
            "case": case,
            "start": start,
            "end": end,
            "obs_cms": part.q.mean(),
            "sim_cms": part[f"{case}_q"].mean(),
            "obs_max_cms": part.q.max(),
            "sim_max_cms": part[f"{case}_q"].max(),
            "obs_t": part.sed.sum() / 1000,
            "sim_t": part[f"{case}_sed"].sum() / 1000,
        }
        if states is not None:
            row.update(
                {
                    name: states.loc[start:end, name].sum()
                    for name in [
                        "precipitation_mm",
                        "liquid_input_mm",
                        "runoff_mm",
                        "lateral_flow_mm",
                    ]
                }
            )
            row["start_swe_mm"] = states.snow_water_mm.shift(1).at[start]
            row["end_swe_mm"] = states.snow_water_mm.at[end]
        rows.append(row)
pd.DataFrame(rows).to_csv(dest / "windows.csv", index=False, float_format="%.10g")
for site in ["black", "cedar"]:
    cases = flows[flows.site.eq(site)].pivot(
        index="case", columns="period", values="kge"
    )
    candidates = cases.drop(["old-ref", "new-bridge"])
    choice = candidates.fit.idxmax()
    print(site, choice, candidates.loc[choice].to_dict())
    years = pd.read_csv(dest / "omit.csv")
    for period in ["fit", "test"]:
        table = years[(years.site == site) & (years.period == period)].pivot(
            index="omitted", columns="case", values="kge"
        )
        print(
            period,
            "winners",
            table[candidates.index].idxmax(axis=1).value_counts().to_dict(),
        )
        for baseline in ["new-ref", "old-ref"]:
            diff = table[choice] - table[baseline]
            print(baseline, diff.min(), diff.max())
