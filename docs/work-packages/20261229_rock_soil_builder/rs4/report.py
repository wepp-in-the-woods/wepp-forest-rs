"""Embed the RS4 tables in an offline, read-only explorer."""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
THEME = HERE.parents[3] / "tools/pages/theme.css"
FILES = ("groups", "inventory", "alternatives")


def render(results):
    tables = {}
    for name in FILES:
        with (results / (name + ".csv")).open(newline="") as stream:
            tables[name] = list(csv.reader(stream))
    for name in ("national", "cases"):
        tables[name] = json.loads((results / (name + ".json")).read_text())
    data = json.dumps(tables, separators=(",", ":")).replace("<", "\\u003c")
    return (
        (HERE / "viewer.html")
        .read_text()
        .replace("/*THEME*/", THEME.read_text())
        .replace("/*DATA*/", data)
    )


if __name__ == "__main__":
    (HERE / "national.html").write_text(render(HERE / "results"))
