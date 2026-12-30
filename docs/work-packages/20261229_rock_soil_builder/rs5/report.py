"""Embed the checked regional results with no runtime dependencies."""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def render(root):
    files = (
        "sites",
        "flux",
        "annual",
        "ofes",
        "mapunits",
        "controls",
        "events",
        "ratio25",
    )
    data = {}
    for stem in files:
        with (root / (stem + ".csv")).open(newline="") as f:
            data[stem] = list(csv.reader(f))
    data["timing"] = json.loads((root / "timing.json").read_bytes())
    study = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    return (
        (HERE / "viewer.html")
        .read_text()
        .replace("/*THEME*/", theme)
        .replace("/*DATA*/", study)
    )


if __name__ == "__main__":
    (HERE / "regional.html").write_text(render(HERE / "results"))
