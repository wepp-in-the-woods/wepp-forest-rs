"""Self-contained charts with separately compressed winters and exact score tables."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from simulate import ROOT, TRIALS


def read(name):
    return pd.read_csv(ROOT / (name + ".csv"))


def build(work):
    x = pd.read_parquet(work / "observed.parquet")
    obs = x[
        [
            "rain",
            "snow",
            "q1",
            "q5",
            "manual",
            "counter",
            "depth",
            "skin",
            "skin_ok",
            "probes",
            "air",
            "albedo",
            "sw",
            "lw",
            "substitute",
        ]
    ].copy()
    obs.skin = obs.skin.where(obs.skin_ok)
    obs = obs.drop(columns="skin_ok")
    frames = [obs]
    for case in TRIALS:
        y = pd.read_parquet(work / (case + ".parquet"))[
            ["swe", "depth", "temp", "out", "melt"]
        ]
        y["temp"] = y.temp.where(y.swe > 0)
        frames.append(y.add_prefix(case + "_"))
    full = pd.concat(frames, axis=1)
    data = {"fields": list(full), "winters": {}}
    for yr, row in full.groupby(x.season):
        raw = row.to_json(
            orient="values", date_format="iso", double_precision=4
        ).encode()
        data["winters"][yr] = {
            "start": row.index[0].isoformat(),
            "data": base64.b64encode(gzip.compress(raw, mtime=0)).decode(),
        }
    events = read("events")
    data["events"] = [
        [e.season, e.start[:16], e.hours]
        for e in events[events.source == "q5"].itertuples()
    ]
    for name in ["storage", "flow", "storms", "seasons", "temperature", "following"]:
        frame = read(name)
        data[name] = json.loads(
            frame[frame.case.isin(TRIALS)].to_json(orient="records", double_precision=7)
        )
    html = (ROOT / "viewer.html").read_text()
    for key, v in {
        "DATA": json.dumps(data, allow_nan=False, separators=(",", ":")),
        "THEME": (ROOT.parents[3] / "tools/pages/theme.css").read_text(),
        "CSS": (ROOT.parent / "air/air.css").read_text(),
    }.items():
        html = html.replace("@@" + key + "@@", v)
    (ROOT / "coupled.html").write_text(html)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
