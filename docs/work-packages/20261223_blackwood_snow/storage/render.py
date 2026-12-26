"""Build a self-contained offline report from distributed daily records."""

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from run_study import HERE, SITES

# isort: split
from measure import WY, YEARS


def data(work):
    payload = {}
    for site, row in SITES.iterrows():
        a = pd.read_parquet(work / f"{site}.parquet")
        station = {"name": row["name"]}
        for y in YEARS:
            values = {}
            b = a[WY == y]
            for (label, field), x in b.items():
                if field in ["p", "obs_p", "melt_mm", "snow"] or (
                    field == "liq" and label.endswith("_zero")
                ):
                    continue
                scale = 1000 if field == "d" else 100
                values.setdefault(label, {})[field] = [
                    None if np.isnan(v) else int(v) for v in np.rint(x * scale)
                ]
            station[str(y)] = values
        payload[str(site)] = station
    return payload


def rows(name):
    frame = pd.read_csv(HERE / f"{name}.csv")
    return frame[frame["mode"] == "D"].to_json(orient="records")


if __name__ == "__main__":
    template = (HERE / "viewer.html").read_text()
    for k, v in {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "STYLE": (HERE.parent / "air/air.css").read_text(),
        "DATA": json.dumps(data(Path(sys.argv[1])), separators=(",", ":")),
        "METRICS": rows("metrics"),
        "EVENTS": rows("events"),
        "SPRING": rows("windows"),
    }.items():
        assert template.count("@@" + k + "@@") == 1
        template = template.replace("@@" + k + "@@", v)
    (HERE / "storage.html").write_text(template)
