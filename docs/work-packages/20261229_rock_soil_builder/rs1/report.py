"""Build the offline RS1 review from the published CSV extracts."""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FILES = [
    "scores",
    "contacts",
    "materials",
    "cases",
    "candidates",
    "fallback",
    "fallback_units",
    "area",
    "hidden_contact",
    "sensitivity",
]
source = Path(sys.argv[1])
data = {}
for file in FILES:
    with (source / (file + ".csv")).open(newline="") as stream:
        data[file] = list(csv.reader(stream))
template = (HERE / "viewer.html").read_text()
theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
payload = json.dumps(data, separators=(",", ":")).replace("<", "\\u003c")
Path(sys.argv[2]).write_text(
    template.replace("/*THEME*/", theme).replace("/*DATA*/", payload)
)
