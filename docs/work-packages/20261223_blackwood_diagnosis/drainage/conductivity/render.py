"""Build the offline S12 comparison with the existing Blackwood axes and styling."""

import json
import sys
from pathlib import Path

import pandas as pd
from replay import HERE, MODES

sys.path.insert(0, str(HERE.parent))
from study import CAL, S8, dated

work, dest = map(Path, sys.argv[1:])
base = (S8 / "viewer.html").read_text()
header = base.split("<main>")[0].replace(
    "Streamflow calibration", "Conductivity at 200 mm"
)
header = header.replace(
    "</head>",
    '<meta name="wepp-study" content="Rust fd748085 distributed · Blackwood conductivity controls · 1982–2025">\n</head>',
)
axes = base[base.index("function axes(") : base.index("const year=")]
axes = (
    axes.replace('if(id==="water"){$("year").value="0";drawFlow()}', "")
    .replace("index+(e.key", "focusDay+(e.key")
    .replace("svg.onpointerleave=()=>show(-1);", "")
)
q = dated(CAL / "daily.csv")
days = pd.DataFrame({"gauge": q.obs, "reference": q.D})
for k in ["reference", *MODES]:
    if k != "reference":
        days[k] = dated(work / (k + ".csv")).volume_m3 / 86400
    data = dated(work / (k + "-flows.csv"))
    for name in data:
        days[k + "_" + name] = data[name] / 86400
assert len(days) == 16071 and not days.isna().any().any()
score = pd.read_csv(dest / "scores.csv")
floods = pd.read_csv(dest / "floods.csv")
data = {
    "days": days.rename_axis("date")
    .reset_index()
    .assign(date=days.index.strftime("%Y-%m-%d"))
    .round(7)
    .to_dict("list"),
    "scores": score.round(8).to_dict("records"),
    "floods": floods.to_dict("records"),
}
page = header + (HERE / "viewer.html").read_text().replace("/*AXES*/", axes).replace(
    "/*DATA*/", json.dumps(data, separators=(",", ":"), allow_nan=False)
)
(dest / "conductivity.html").write_text(page)
