"""Generate a self-contained interactive storage and hydraulic response comparison."""

import csv
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
R = HERE / "results"


def main():
    data = {}
    for label in ["scores", "budgets", "exposure", "seasonal"]:
        with (R / (label + ".csv")).open() as f:
            data[label] = list(csv.DictReader(f))
    d = pd.read_csv(R / "daily.csv")
    data["day"] = d.round(8).to_dict(orient="list")
    data["csv"] = (R / "scores.csv").read_text()
    html = (
        (HERE / "viewer.html")
        .read_text()
        .replace("__THEME__", (HERE.parents[3] / "tools/pages/theme.css").read_text())
        .replace("__DATA__", json.dumps(data, separators=(",", ":"), allow_nan=False))
    )
    (HERE / "storage.html").write_text(html)


if __name__ == "__main__":
    main()
