"""Build the standalone GW1 report from verified reductions."""

import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
page = (HERE / "return-viewer.html").read_text()
theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
data = {}
for name in ("events", "periods", "sources", "sections"):
    with (HERE / "results" / (name + ".csv")).open() as src:
        data[name] = list(csv.DictReader(src))
page = page.replace("__THEME__", theme).replace(
    "__DATA__", json.dumps(data, separators=(",", ":"))
)
(HERE.parent / "return.html").write_text(page)
