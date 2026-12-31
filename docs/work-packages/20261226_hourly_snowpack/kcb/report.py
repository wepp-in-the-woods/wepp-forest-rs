"""Embed the verified response tables and project style in a standalone report."""

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def build(folder):
    data = []
    keys = ["basin", "unit", "soil", "mode", "kcb"]

    def table(name):
        return pd.read_csv(folder / f"{name}.csv").set_index(keys).sort_index()

    events = table("events")
    daily = table("daily")
    for key, row in table("response").iterrows():
        days = daily.loc[key]
        storms = events.loc[[key]].sort_values("start")
        cedar = key[0] == "cedar"
        data.append(
            {
                **dict(zip(keys, key, strict=True)),
                "summer": row.jas94,
                "rate": row.rate94,
                "deep": row.deep94,
                "annual": row.annual_et,
                "water": row.annual_delivery,
                "start": storms.opening_deep.iloc[0],
                "event": storms.delivery.iloc[0],
                "wet": storms.delivery.iloc[-1],
                "dates": days.date.tolist(),
                "trace": days["deep" if cedar else "delivery"].round(4).tolist(),
            }
        )
    html = (HERE / "viewer.html").read_text()
    css = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    payload = json.dumps(data, allow_nan=False, separators=(",", ":"))
    (folder / "kcb.html").write_text(
        html.replace("/*THEME*/", css).replace("/*DATA*/", payload)
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
