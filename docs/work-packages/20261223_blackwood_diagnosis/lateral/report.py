"""Package the original Blackwood plotting helpers with the lateral flow experiments."""

import argparse
import json
from pathlib import Path

import pandas as pd
from series import HERE, MODELS, SCORED, histories

# series installs the spring analysis path.
from study import S8


def render(work, control, out):
    base = (S8 / "calibration/viewer.html").read_text()
    header = base.split("<main>")[0].replace("Streamflow calibration", "Lateral flow")
    axes = base[base.index("function axes(") : base.index("const year=")].replace(
        'if(id==="water"){$("year").value="0";drawFlow()}', ""
    )
    q = pd.read_csv(work / "outlet.csv")
    assert q.date.tolist() == SCORED.strftime("%Y-%m-%d").tolist()
    data = q.to_dict("list")
    frames = histories(work, control, MODELS)
    for model, z in frames.items():
        for field in ["supply", "surface", "lateral", "gain", "liquid", "soil"]:
            data[model + "_" + field] = z[field].round(6).tolist()
    cases = pd.read_csv(out / "panel.csv").to_dict("records")
    hourly = pd.read_csv(out / "examples.csv")
    hours = {}
    for (h, plane, k), v in hourly.groupby(["hill", "ofe", "model"]):
        assert v.hour.tolist() == list(range(1, 25))
        key = str(h) + " / " + str(plane)
        hours.setdefault(key, {})[k] = {
            f: (v[f] * 1000).round(6).tolist()
            for f in ["input", "lat", "ret", "unsupported", "wet", "storage"]
        }
    page = header + (HERE / "viewer.html").read_text().replace("/*AXES*/", axes)
    for tag, payload in [("DATA", data), ("PANEL", cases), ("HOURS", hours)]:
        page = page.replace(
            "/*" + tag + "*/",
            json.dumps(payload, separators=(",", ":"), allow_nan=False),
        )
    (out / "lateral.html").write_text(page)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("work", type=Path)
    ap.add_argument("control", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    render(a.work, a.control, a.out)
