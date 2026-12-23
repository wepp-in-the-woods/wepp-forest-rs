"""Make a standalone daily comparison using the existing Blackwood chart design."""

import argparse
import json
from pathlib import Path

import pandas as pd
from hydrology import MODES, SCORED, water
from study import S8

HERE = Path(__file__).resolve().parent


def render(root, out):
    base = (S8 / "calibration/viewer.html").read_text()
    header = base.split("<main>")[0].replace(
        "Streamflow calibration", "Winter storm placement"
    )
    axes = base[base.index("function axes(") : base.index("const year=")]
    axes = axes.replace('if(id==="water"){$("year").value="0";drawFlow()}', "")
    q = pd.read_csv(root / "outlet.csv")
    assert q.date.tolist() == SCORED.strftime("%Y-%m-%d").tolist()
    data = q.to_dict("list")
    t = water(root)
    for key in MODES:
        for field in [
            "swe",
            "liquid",
            "soil",
            "supply",
            "precip",
            "surface",
            "lateral",
            "base",
            "et",
        ]:
            data[key + "_" + field] = t[key].loc[SCORED, field].round(6).tolist()
    template = (HERE / "viewer.html").read_text()
    page = header + template.replace("/*AXES*/", axes).replace(
        "/*DATA*/", json.dumps(data, separators=(",", ":"), allow_nan=False)
    )
    (out / "placement.html").write_text(page)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("trial", type=Path)
    ap.add_argument("out", type=Path)
    a = ap.parse_args()
    render(a.trial, a.out)
