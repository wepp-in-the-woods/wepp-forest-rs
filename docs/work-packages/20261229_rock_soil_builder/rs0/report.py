"""Embed the RS0 tables in an offline, read-only explorer."""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
THEME = HERE.parents[3] / "tools/pages/theme.css"
FILES = (
    "surveys",
    "survey_signals",
    "checks",
    "examples",
    "example_horizons",
    "example_restrictions",
    "conductivity",
    "restrictions",
)


def render(results):
    tables = {}
    for name in FILES:
        with (results / (name + ".csv")).open(newline="") as stream:
            tables[name] = list(csv.reader(stream))
    data = json.dumps(tables, separators=(",", ":")).replace("<", "\\u003c")
    return (
        (HERE / "viewer.html")
        .read_text()
        .replace("/*THEME*/", THEME.read_text())
        .replace("/*DATA*/", data)
    )


if __name__ == "__main__":
    (HERE / "coverage.html").write_text(render(HERE / "results"))
