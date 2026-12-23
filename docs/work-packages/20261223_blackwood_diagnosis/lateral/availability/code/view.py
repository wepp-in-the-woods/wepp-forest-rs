"""Build a standalone interactive report using the existing Blackwood plotting helpers."""

import json

import numpy as np
import pandas as pd
from common import S8, SCORED, Path, dest, lat, models
from summarize import series


def load(key):
    return pd.read_csv(dest / (key + ".csv"))


def records(table):
    return json.loads(table.to_json(orient="records", double_precision=11))


day = load("discharge")
assert day.date.tolist() == SCORED.strftime("%Y-%m-%d").tolist()
data = day.to_dict("list")
for m in models:
    z = series(m).loc[SCORED]
    for k in ["surface", "lateral", "supply", "soil", "liquid", "et", "deep"]:
        data[m + "_" + k] = z[k].round(6).tolist()

history = {}
h = load("hours-mm").merge(
    load("lateral-trace"),
    on=["model", "hill", "ofe", "date", "hour"],
    validate="one_to_one",
)
np.testing.assert_allclose(h.lateral, h.lateral_mm, rtol=1e-10, atol=1e-12)
for (hill, ofe, m), d in h.groupby(["hill", "ofe", "model"]):
    assert len(d) == 38 * 24 and np.array_equal(d.hour, np.tile(np.arange(1, 25), 38))
    k = f"{hill} / {ofe}"
    n = 6 if hill == 572 else 4
    fields = [
        "input",
        "lateral",
        "request_mm",
        "available_mm",
        "return",
        "surface_donor",
        "bottom_donor",
        "top200",
        "lower",
        "opening",
        "mask",
        "net_down2",
    ]
    fields += [
        f + str(j)
        for j in range(1, n + 1)
        for f in ["opening", "down", "up", "pre", "lat", "closing"]
    ]
    values = d[fields].round(6).to_dict("list")
    values["cap"] = [round(d.iloc[0]["ul" + str(j)], 6) for j in range(1, n + 1)]
    history.setdefault(k, {})[m] = values
swaps = load("swaps")
template = Path(__file__).with_name("view.html").read_text()
base = (S8 / "calibration/viewer.html").read_text()
original = (lat / "viewer.html").read_text()
header = base.split("<main>")[0].replace("Streamflow calibration", "Hourly percolation")
axes = base[base.index("function axes(") : base.index("const year=")].replace(
    'if(id==="water"){$("year").value="0";drawFlow()}', ""
)
period = original[
    original.index('<nav aria-label="Outlet period">') : original.index(
        '<section id="panel">'
    )
]
period = period.replace(
    '<option value="soil">',
    '<option value="et">Evapotranspiration</option><option value="deep">Deep percolation</option><option value="soil">',
)
draw = (
    original[original.index("const sum=") : original.index("function ratios()")]
    .replace("/*AXES*/", axes)
    .replace("mode='routing'", "mode='factorial'")
)
handlers = (
    original[original.index("function period(") : original.index("$('scope').onchange")]
    + original[
        original.index("$('download').onclick") : original.index("function render()")
    ]
)
page = header + template.replace("<!--PERIOD-->", period).replace(
    "/*DRAW*/", draw
).replace("/*EVENTS*/", handlers)
for tag, obj in [
    ("DATA", data),
    ("HILLS", history),
    ("SWAPS", records(swaps)),
    ("FLOODS", records(load("floods"))),
    ("SED", records(load("sediment"))),
    ("DATES", h[h.model.eq("D10") & h.hill.eq(572)].date.tolist()),
]:
    page = page.replace(
        "/*" + tag + "*/", json.dumps(obj, separators=(",", ":"), allow_nan=False)
    )
(dest / "availability.html").write_text(page)
