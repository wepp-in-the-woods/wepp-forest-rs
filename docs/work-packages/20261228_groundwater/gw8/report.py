"""Build GW8 from checked reductions. No model execution."""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"


def read(path):
    with path.open() as f:
        return [dict(row) for row in csv.DictReader(f)]


def build():
    data = {}
    for file in (
        "discharge",
        "events",
        "patterns",
        "pilot",
        "flow",
        "runtime",
        "closure",
        "months",
        "budgets",
        "windows",
        "sections",
    ):
        path = RESULTS / (file + ".csv")
        if path.exists():
            data[file] = read(path)
    if "flow" in data:
        data["network"] = read(RESULTS / "network/patterns.csv")
    for file in ("daily", "loads"):
        rows = read(RESULTS / (file + ".csv"))
        data[file] = {
            key: [
                r[key]
                if key == "date"
                else int(r[key] == "True")
                if key == "estimated"
                else float(r[key])
                for r in rows
            ]
            for key in rows[0]
        }
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    template = (HERE / "gw8-viewer.html").read_text()
    (HERE.parent / "qualification.html").write_text(
        template.replace("__THEME__", theme).replace(
            "__DATA__", json.dumps(data, separators=(",", ":"), allow_nan=False)
        )
    )


if __name__ == "__main__":
    build()
