"""Classify all simulation days by the control runoff sources and forcing."""

import ast
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

root, inputs = map(Path, sys.argv[1:])
result = root / "report"
cases = pd.read_csv(inputs / "cases.csv")
combined = []
examples = []
for i in cases.representative.unique():
    t = {
        v: pd.read_parquet(root / f"{i}/{v}.parquet")
        for v in ["control", "hourly", "late", "direct"]
    }
    b = t["control"]
    g = pd.DataFrame(
        {
            "source": np.select(
                [b.runoff_mm == 0, b.direct_mm == 0, b.return_mm == 0],
                ["dry", "return", "storm"],
                default="mixed",
            ),
            "melt": b["melt"],
            "n": 1,
        }
    )
    for v, d in t.items():
        g[v + "_sed_kg_m"] = d.sed_leave_kg_m
        g[v + "_q_mm"] = d.runoff_mm
        g[v + "_events"] = (d.sed_leave_kg_m > 0).astype(int)
    g["added"] = ((b.sed_leave_kg_m == 0) & (t["hourly"].sed_leave_kg_m > 0)).astype(
        int
    )
    g["removed"] = ((b.sed_leave_kg_m > 0) & (t["hourly"].sed_leave_kg_m == 0)).astype(
        int
    )
    g["added_sed_kg_m"] = g.added * t["hourly"].sed_leave_kg_m
    h = t["hourly"]
    stable = (h.return_mm > 0) & (h.direct_mm == 0)
    g["trial_return_only_days"] = stable.astype(int)
    g["trial_return_only_change_kg_m"] = (h.sed_leave_kg_m - b.sed_leave_kg_m).where(
        stable, 0
    )
    combined.append(g.groupby(["source", "melt"]).sum())
s = pd.concat(combined).groupby(level=[0, 1]).sum()
s["change_kg_m"] = s.hourly_sed_kg_m - s.control_sed_kg_m
s.to_csv(result / "sources.csv", float_format="%.12g")
print(
    s[
        [
            "n",
            "control_sed_kg_m",
            "hourly_sed_kg_m",
            "change_kg_m",
            "added",
            "removed",
            "added_sed_kg_m",
        ]
    ]
)
for i, y, j in [(42, 66, 102), (93, 89, 41), (44, 80, 197)]:
    for v in ["control", "hourly", "late"]:
        p = subprocess.run(
            [
                root / "rust/target/release/wepp-forest-rs",
                "run",
                f"p{i}.run",
                "--trace",
                str(y),
                str(j),
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            check=True,
            text=True,
            cwd=inputs / "canonical/runs",
            env=dict(
                {k: x for k, x in os.environ.items() if not k.startswith("WEPP_")},
                PEAK_TRIAL=v,
            ),
        )
        date = pd.Timestamp(1999 + y, 1, 1) + pd.Timedelta(days=j - 1)
        df = pd.DataFrame({"id": i, "date": date, "trial": v, "hour": np.arange(1, 25)})
        for name in ["soil", "direct", "return"]:
            (line,) = [
                line for line in p.stderr.splitlines() if line.startswith(name + "_m=")
            ]
            df[name + "_mm"] = np.array(ast.literal_eval(line.split("=")[1])) * 1000
        df["combined_mm"] = df.return_mm + df.direct_mm
        examples.append(df)
pd.concat(examples).to_csv(result / "hours.csv", float_format="%.12g", index=False)
