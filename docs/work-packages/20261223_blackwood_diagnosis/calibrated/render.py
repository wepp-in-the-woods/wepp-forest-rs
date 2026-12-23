"""Embed the scores, daily series and water summaries in one offline file."""

import json
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
lat = here.parent / "lateral"
S8 = here.parents[1] / "20261222_s8_blackwood"
dest = Path("results")

base = (S8 / "calibration/viewer.html").read_text()
original = (lat / "viewer.html").read_text()
header = base.split("<main>")[0].replace(
    "Streamflow calibration", "Calibrated Blackwood comparison"
)
header = header.replace(
    "</head>",
    '<meta name="wepp-study" content="Fortran 260430 · Rust fd748085 standard and distributed · Matched calibration, 1982–2025">\n</head>',
)
axes = base[base.index("function axes(") : base.index("const year=")].replace(
    'if(id==="water"){$("year").value="0";drawFlow()}', ""
)
# Preserve the highlighted event as the starting point for arrow keys.
axes = axes.replace("   read(i)", "   index=read(i) ?? i")
helpers = original[
    original.index("const sum=") : original.index("function draw()")
].replace("/*AXES*/", axes)
template = Path(__file__).with_name("viewer.html").read_text()
helpers = helpers.replace("badge(k,k+", "badge(k,labels[k]+")
page = header + template.replace("/*HELPERS*/", helpers)
for name in ["daily", "scores", "floods", "sediment", "weeks", "water", "season"]:
    frame = pd.read_csv(dest / f"{name}.csv")
    if name == "scores":
        frame = frame.drop(columns="volume_m3")
    data = frame.to_dict("list" if name == "daily" else "records")
    page = page.replace(
        "/*" + name + "*/", json.dumps(data, separators=(",", ":"), allow_nan=False)
    )
(dest / "three.html").write_text(page)
