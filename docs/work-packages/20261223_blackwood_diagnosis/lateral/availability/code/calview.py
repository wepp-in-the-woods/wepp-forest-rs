"""Combine the four calibrated daily records with the Blackwood chart and score helpers."""

import json
from pathlib import Path

import pandas as pd
from common import S8, dest, lat

base = (S8 / "calibration/viewer.html").read_text()
original = (lat / "viewer.html").read_text()
header = base.split("<main>")[0].replace(
    "Streamflow calibration", "Calibrated Blackwood comparison"
)
axes = base[base.index("function axes(") : base.index("const year=")].replace(
    'if(id==="water"){$("year").value="0";drawFlow()}', ""
)
helpers = original[
    original.index("const sum=") : original.index("function draw()")
].replace("/*AXES*/", axes)
template = Path(__file__).with_name("calview.html").read_text()
page = header + template.replace("/*HELPERS*/", helpers)
for name in ["daily", "scores", "floods", "sediment"]:
    frame = pd.read_csv(dest / f"calibrated-{name}.csv")
    data = frame.to_dict("list" if name == "daily" else "records")
    page = page.replace(
        "/*" + name + "*/", json.dumps(data, separators=(",", ":"), allow_nan=False)
    )
(dest / "calibrated.html").write_text(page)
