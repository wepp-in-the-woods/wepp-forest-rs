"""Build the offline Blackwood seasonal and sediment diagnostics."""

import json

import pandas as pd
from replay import HERE


def main():
    folder = HERE / "results"
    water = pd.read_csv(folder / "water.csv")
    summer = water[water.L50T30_opening_only.notna()]
    periods = pd.read_csv(folder / "summer.csv")
    low = periods[periods.period == "low"]
    data = {
        "water": summer.round(8).to_dict("records"),
        "low": low.round(8).to_dict("records"),
        "surveys": json.loads(
            pd.read_csv(HERE / "surveys.csv").to_json(orient="records")
        ),
        "download": (folder / "events.csv").read_text(),
    }
    for name in ["events", "daily", "banks", "months"]:
        data[name] = pd.read_csv(folder / (name + ".csv")).round(8).to_dict("records")
    html = (
        (HERE / "viewer.html")
        .read_text()
        .replace("__THEME__", (HERE.parents[3] / "tools/pages/theme.css").read_text())
        .replace("__DATA__", json.dumps(data, separators=(",", ":"), allow_nan=False))
    )
    (HERE / "recession.html").write_text(html)


if __name__ == "__main__":
    main()
