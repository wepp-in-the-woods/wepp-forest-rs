"""Build a self-contained report. Compress by winter for local random access."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from replay import ARMS, CASES, HERE


def records(name, fields):
    return json.loads(
        pd.read_csv(HERE / (name + ".csv"))[fields.split()].to_json(orient="records")
    )


def build(folder):
    cases = {key: pd.read_parquet(folder / (key + ".parquet")) for key in CASES}
    x = cases["hourly"]
    obs = x[
        [
            "rain",
            "snow",
            "q1",
            "q5",
            "manual",
            "counter",
            "depth",
            "air",
            "sw",
            "albedo",
            "profile",
        ]
    ]
    traces = [
        arm + "_" + field
        for arm in ARMS
        for field in ["swe", "out", "depth"]
        if (arm, field) != ("gate", "depth")
    ] + ["bulk_temp"]
    matrix = pd.concat(
        [obs, *[v[traces].add_prefix(key + "_") for key, v in cases.items()]], axis=1
    )
    winters = {}
    for year, v in matrix.groupby(x.season):
        raw = v.to_json(orient="values", double_precision=4, date_format="iso").encode()
        winters[year] = {
            "start": v.index[0].isoformat(),
            "hours": len(v),
            "data": base64.b64encode(gzip.compress(raw, mtime=0)).decode(),
        }
    ev = pd.read_csv(HERE / "events.csv")
    labels = ev[(ev.case == "hourly") & (ev.source == "q5")]
    events = [(int(r.season), r.start[:16], int(r.n)) for r in labels.itertuples()]
    payload = {
        "winters": winters,
        "events": events,
        "fields": list(matrix),
        "storage": records("storage", "case arm ref n observed simulated bias mae"),
        "flow": records(
            "hourly",
            "case sample arm ref n observed simulated mae observed_ge04 model_ge04 hits empty_end",
        ),
        "common": records(
            "common",
            "sample case source n volume peak tail active flowing_n centroid peak_hour crossed_n first_hour",
        ),
    }
    html = (HERE / "viewer.html").read_text()
    for key, value in {
        "THEME": (HERE.parents[3] / "tools/pages/theme.css").read_text(),
        "CSS": (HERE.parent / "air/air.css").read_text(),
        "DATA": json.dumps(payload, separators=(",", ":"), allow_nan=False),
    }.items():
        html = html.replace("@@" + key + "@@", value)
    (HERE / "replay.html").write_text(html)


if __name__ == "__main__":
    build(Path(sys.argv[1]))
