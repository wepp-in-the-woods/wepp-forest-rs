"""Build the standalone event comparison from the checked-in peak table."""

import csv
import json
from pathlib import Path

here = Path(__file__).resolve().parent
data = (here / "results/peaks.csv").read_text()
theme = (here.parents[2] / "tools/pages/theme.css").read_text()
html = (here / "viewer.html").read_text()
rows = list(csv.DictReader(data.splitlines()))
(here / "blackwood.html").write_text(
    html.replace("__THEME__", theme)
    .replace("__ROWS__", json.dumps(rows))
    .replace("__CSV__", json.dumps(data))
)
