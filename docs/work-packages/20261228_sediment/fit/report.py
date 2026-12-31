"""Render the standalone Blackwood GW7a calibration from verified tables."""

import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def main():
    results = HERE / "results"
    data = {"selected": (results / "selected.txt").read_text().strip()}
    for k in (
        "water",
        "sediment",
        "events",
        "ledger",
        "timing",
        "weeks",
        "peaks",
        "water_checks",
        "sediment_checks",
    ):
        df = pd.read_csv(results / (k + ".csv"))
        data[k] = json.loads(df.to_json(orient="records", double_precision=9))
    for k in ["flow", "loads"]:
        data[k] = pd.read_csv(results / (k + ".csv")).round(7).to_dict("list")
    data["csv"] = {
        k: (results / (k + ".csv")).read_text()
        for k in ["water", "sediment", "events", "weeks"]
    }
    page = (
        (HERE / "viewer.html")
        .read_text()
        .replace("__THEME__", (HERE.parents[3] / "tools/pages/theme.css").read_text())
        .replace("__DATA__", json.dumps(data, allow_nan=False, separators=(",", ":")))
    )
    (HERE / "fit.html").write_text(page)


if __name__ == "__main__":
    main()
