"""Pick on 1982–85 daily KGE only. Retain the later years separately."""

import sys
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parents[1] / "20261214_blackwood_hydrology"))
from score_flow import data, inputs, metrics, test, train

base, work = (Path(x).resolve() for x in sys.argv[1:3])
obs = inputs().q
rows = []
flows = {"obs": obs}
for p in [100] + sorted(int(f.name[1:]) for f in work.glob("p[0-9]*") if f.is_dir()):
    d = data(base if p == 100 else work / f"p{p}", 13)
    flows[p] = d.q
    for period, window in [("train", train), ("test", test)]:
        rows.append(
            dict(
                precip_pct=p, period=period, **metrics(d.q.loc[window], obs.loc[window])
            )
        )
a = pd.DataFrame(rows)
pick = a[a.period.eq("train")].sort_values("kge", ascending=False).iloc[0].precip_pct
print(
    a[
        [
            "precip_pct",
            "period",
            "kge",
            "nse",
            "bias_pct",
            "sd_ratio",
            "r",
            "mean_cms",
            "max_cms",
        ]
    ]
    .round(4)
    .to_string(index=False)
)
print("Selected", pick)
(work / "selected").write_text(str(pick))
a.to_csv(here / "flow.csv", index=False, float_format="%.12g")
pd.DataFrame(flows).to_csv(work / "flows.csv")
