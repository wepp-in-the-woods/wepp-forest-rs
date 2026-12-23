"""Build the offline spring viewer using S8 chart functions and local results."""

import argparse
import json
from pathlib import Path

import pandas as pd
from study import FACT, MODELS, S8

HERE = Path(__file__).resolve().parent


def render(root):
    base = (S8 / "calibration/viewer.html").read_text()
    header = base.split("<main>")[0].replace(
        "Streamflow calibration", "April–July hydrology"
    )
    axes = base[base.index("function axes(") : base.index("const year=")]
    axes = axes.replace('if(id==="water"){$("year").value="0";drawFlow()}', "")
    daily = pd.read_csv(root / "daily.csv")
    years = pd.read_csv(root / "years.csv")
    captures = {}
    for field in [
        "liquid",
        "supply",
        "surface",
        "lateral",
        "soil",
        "swe",
        "et",
        "base",
        "precip",
    ]:
        for key in MODELS:
            name = key + "_" + field
            captures[name] = (daily[name] / FACT).round(6).tolist()
    for key in ["obs", *MODELS, "estimated", "flag"]:
        captures[key] = daily[key].tolist()
    assert len(daily) == 44 * 122 and years.year.tolist() == list(range(1982, 2026))
    outlet = pd.read_csv(root / "outlet.csv")
    assert len(outlet) == 16071
    payload = {
        "record": outlet[
            ["date", "obs", "F", "S", "D", "estimated", "flag"]
        ].values.tolist(),
        "values": captures,
        "years": years.year.tolist(),
        "quartiles": years.quartile.tolist(),
    }
    template = (HERE / "viewer.html").read_text()
    page = header + template.replace("/*AXES*/", axes).replace(
        "/*DATA*/", json.dumps(payload, separators=(",", ":"), allow_nan=False)
    )
    (root / "spring.html").write_text(page)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("results", type=Path)
    render(ap.parse_args().results)
