"""Rerank complete model histories without individual fit years or score terms."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "20261215_channel_armoring"))
from data import gauge

work = Path(sys.argv[1])
p = int((work / "selected").read_text())
scores = pd.read_csv(here / "scores.csv")
fits = scores[
    (scores.period == "fit") & (scores.precip_pct == p) & scores.settling.notna()
].set_index("case")
obs = gauge("black")
obs = obs[obs.period == "fit"]
obs["year"] = obs.index.year
assert obs[obs.event > 0].groupby("event").year.nunique().max() == 1
results = []
for case, row in fits.iterrows():
    d = obs.copy()
    y = pd.read_csv(
        work / case / "out/sediment_budget.csv", float_precision="round_trip"
    )
    d["sim"] = y.loc[y.year.between(1982, 1985), "outlet_kg"].to_numpy()
    for omit in [0, 1982, 1983, 1984, 1985]:
        sub = d[d.year != omit]
        group = sub.groupby("event")[["sim", "obs_sed"]].sum()
        log_err = abs(np.log(group.sim / group.obs_sed))
        med = log_err.drop(0).median()
        outside = log_err[0]
        total = abs(np.log(sub.sim.sum() / sub.obs_sed.sum()))
        joint = (med + outside + total) / 3
        if not omit:
            np.testing.assert_allclose(joint, row.score, rtol=1e-10)
        results.append(
            {
                "case": case,
                "omit": omit,
                "joint": joint,
                "typical_event": med,
                "outside": outside,
                "all_days": total,
                "event_and_outside": (med + outside) / 2,
            }
        )
data = pd.DataFrame(results)
winners = []
for year, group in data.groupby("omit"):
    for term in (
        ["joint"]
        if year
        else ["joint", "typical_event", "outside", "all_days", "event_and_outside"]
    ):
        row = group.sort_values([term, "case"]).iloc[0]
        winners.append(
            {
                "omit_year": year,
                "criterion": term,
                "case": row["case"],
                "fit_error": row[term],
            }
        )
later = scores[scores.period == "test"][
    ["case", "hits", "event_t", "outside_t", "unmatched", "score"]
]
r = pd.DataFrame(winners).merge(later, on="case", how="left", validate="many_to_one")
r.to_csv(here / "stability.csv", index=False, float_format="%.12g")
print(r.round(3).to_string(index=False))
