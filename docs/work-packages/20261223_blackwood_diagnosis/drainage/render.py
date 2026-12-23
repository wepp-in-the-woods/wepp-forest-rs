"""Build a standalone comparison using the Blackwood chart and color conventions."""

import json
import sys
from pathlib import Path

import pandas as pd
from study import HERE, M3_MM, S8

dest = Path(sys.argv[1])
base = (S8 / "viewer.html").read_text()
header = base.split("<main>")[0].replace(
    "Streamflow calibration", "Lateral flow in November and December"
)
header = header.replace(
    "</head>",
    '<meta name="wepp-study" content="Fortran 260430 · Rust fd748085 standard and distributed · Calibrated lateral flow, November–December 1982–2025">\n</head>',
)
axes = base[base.index("function axes(") : base.index("const year=")].replace(
    'if(id==="water"){$("year").value="0";drawFlow()}', ""
)
# One date cursor across both panels. Keep keyboard and pointer selection in sync.
axes = axes.replace("index+(e.key", "focusDay+(e.key").replace(
    "svg.onpointerleave=()=>show(-1);", ""
)
previous = (HERE.parent / "calibrated/viewer.html").read_text()
palette = previous[previous.index("const labels=") : previous.index("/*HELPERS*/")]
template = (HERE / "viewer.html").read_text()
d = pd.read_csv(dest / "flows.csv").merge(
    pd.read_csv(dest / "shares.csv"), on="date", validate="one_to_one"
)
spells = pd.read_csv(dest / "spells.csv")
x = {
    "days": d.round(7).to_dict("list"),
    "profiles": pd.read_csv(dest / "examples.csv").to_dict("records"),
    "scale": M3_MM / 86400,
    "recessions": spells.groupby(["clock", "model"])
    .agg(
        n=("ratio", "size"),
        ratio=("ratio", "median"),
        start=("q0_m3_s", "median"),
        end=("q7_m3_s", "median"),
    )
    .reset_index()
    .to_dict("records"),
}
page = header + template.replace("/*AXES*/", axes).replace(
    "/*PALETTE*/", palette
).replace("/*DATA*/", json.dumps(x, separators=(",", ":"), allow_nan=False))
(dest / "drainage.html").write_text(page)
