"""Generate the standalone compaction comparison from archived and replayed data."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from measure_load import ARMS, HERE, KEYS, SITES

DISPLAY = ["tracked", "melt", "isothermal", "creep"]


def daily(work):
    for site in SITES.index:
        for case in KEYS:
            f = pd.read_parquet(work / f"{site}-{case}.parquet")
            for arm in ARMS:
                fields = {}
                for name in ["obs", *DISPLAY]:
                    x = f["obs" if name == "obs" else arm + "_" + name]
                    fields[name + "_s"] = x.s
                    fields[name + "_d"] = x.d
                    fields[name + "_rho"] = x.s / x.d.where(x.d > 0)
                x = f[arm + "_creep"]
                for k in ["temp", "shrink", "liq", "melt_mm"]:
                    fields[k] = x[k]
                raw = (
                    pd.DataFrame(fields)
                    .to_json(orient="values", date_format="iso", double_precision=3)
                    .encode()
                )
                yield (
                    f"{site}-{case}-{arm}",
                    base64.b64encode(
                        gzip.compress(raw, compresslevel=6, mtime=0)
                    ).decode(),
                )


if __name__ == "__main__":
    page = (HERE / "viewer.html").read_text()
    old = pd.read_csv(HERE.parent / "compaction/metrics.csv")
    metrics = pd.concat([pd.read_csv(HERE / "metrics.csv"), old[old.law == "melt"]])
    seasonal = pd.read_csv(HERE / "seasonal.csv")
    select = seasonal[seasonal.law.isin(DISPLAY) & (seasonal.month <= 5)]
    for k, v in {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "STYLE": (HERE.parent / "air/air.css").read_text(),
        "SITES": json.dumps(SITES.name.to_dict()),
        "METRICS": metrics[metrics["mode"] == "D"].to_json(
            orient="records", double_precision=6
        ),
        "MONTHLY": select.to_json(orient="records", double_precision=6),
        "DATA": json.dumps(dict(daily(Path(sys.argv[1])))),
    }.items():
        assert page.count("@@" + k + "@@") == 1
        page = page.replace("@@" + k + "@@", v)
    (HERE / "load.html").write_text(page)
