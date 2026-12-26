"""Embed a compressed daily record per station, climate, phase and drainage choice."""

import base64
import gzip
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from evaluate import ALL, ARMS, HERE, KEYS, SITES


def daily(work):
    result = {}
    for site in SITES.index:
        for case in KEYS:
            f = pd.read_parquet(work / f"{site}-{case}.parquet")
            for arm in ARMS:
                values = {}
                for name in ["obs", *ALL]:
                    series = f["obs" if name == "obs" else arm + "_" + name]
                    values[name + "_s"] = series.s
                    values[name + "_d"] = series.d
                    values[name + "_rho"] = series.s / series.d.where(series.d > 0)
                    if name == "tracked":
                        values["ice_c"] = series.temp
                        values["cold_mj"] = series.cold_mj
                        values["warm_h"] = series.warm_h
                        values["melt_mm"] = series.melt_mm
                frame = pd.DataFrame(values).replace([np.inf, -np.inf], np.nan)
                raw = frame.to_json(
                    orient="values", date_format="iso", double_precision=3
                ).encode()
                result[f"{site}-{case}-{arm}"] = base64.b64encode(
                    gzip.compress(raw, compresslevel=6, mtime=0)
                ).decode()
    return result


def pair():
    z = pd.read_csv(HERE / "settling.csv")
    rows = []
    for name in ALL:
        a = z[z.law == name]
        x = a[(a.date == "2019-02-26") & (a.hour == 20)].set_index("mode")
        y = a[(a.date == "2019-03-02") & (a.hour == 16)].set_index("mode")
        loss = 1000 * (x.depth0_m - x.depth_m)
        rows.append([loss.D, loss.S, abs(y.release_mm.D - y.release_mm.S)])
    return json.dumps(rows)


def table(name):
    df = pd.read_csv(HERE / (name + ".csv"))
    return df[df["mode"] == "D"].to_json(orient="records", double_precision=6)


if __name__ == "__main__":
    page = (HERE / "viewer.html").read_text()
    for k, v in {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "STYLE": (HERE.parent / "air/air.css").read_text(),
        "SITES": json.dumps(SITES.name.to_dict()),
        "PAIR": pair(),
        "METRICS": table("metrics"),
        "HEAT": table("temperature"),
        "MONTHLY": pd.read_csv(HERE / "seasonal.csv")
        .query("1 <= month <= 5")
        .to_json(orient="records", double_precision=4),
        "DATA": json.dumps(daily(Path(sys.argv[1]))),
    }.items():
        assert page.count("@@" + k + "@@") == 1
        page = page.replace("@@" + k + "@@", v)
    (HERE / "compaction.html").write_text(page)
