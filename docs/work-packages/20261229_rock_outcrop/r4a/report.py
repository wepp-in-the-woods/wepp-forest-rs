"""Build a self-contained performance addendum from published tables."""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(folder, output):
    inputs = {}
    for name in [
        "annual",
        "sizes",
        "inventory",
        "cross",
        "scan",
        "samples",
        "network",
        "baseline",
    ]:
        with (folder / (name + ".csv")).open() as handle:
            inputs[name] = list(csv.DictReader(handle))
    with (HERE.parent / "r4/results/cost.csv").open() as handle:
        inputs["cost"] = [r for r in csv.DictReader(handle) if r["scope"] == "network"]
    # Only the totals are needed for the full inventory.
    rows = inputs.pop("inventory")
    inputs["totals"] = {
        a: {
            k: sum(int(r[k]) for r in rows if r["arm"] == a)
            for k in ["events", "zero", "det", "dep", "complete", "file_bytes"]
        }
        for a in ["A", "D0"]
    }
    style = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    data = json.dumps(inputs, separators=(",", ":"), allow_nan=False)
    html = (
        (HERE / "viewer.html")
        .read_text()
        .replace("@@STYLE@@", style)
        .replace("@@DATA@@", data)
    )
    output.write_text(html)


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
