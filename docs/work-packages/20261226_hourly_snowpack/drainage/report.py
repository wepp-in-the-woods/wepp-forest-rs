"""Package the drainage comparison and separate gauge context for offline viewing."""

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def build(out):
    def read(name):
        return pd.read_csv(out / f"{name}.csv")

    gauge = {}
    daily = read("daily")
    for b, group in daily.groupby("basin"):
        channel = pd.read_csv(HERE.parent / f"n5/{b}.csv", index_col="date")
        dates = group.date.unique()
        assert not channel.loc[dates, "estimated"].any()
        gauge.update(channel.loc[dates, "obs"].to_dict())
    budgets = read("budgets")[
        ["basin", "mode", "arm", "m9", "jas_uptake", "annual_et", "annual_delivery"]
    ]
    storms = read("events").merge(
        budgets, on=["basin", "mode", "arm"], validate="many_to_one"
    )
    payload = {
        "observed": gauge,
        "events": storms.to_dict("records"),
        "daily": daily.to_dict("records"),
        "matched": read("matched").query("scope=='terminal'").to_dict("records"),
    }
    source = (HERE / "viewer.html").read_text()
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    (out / "drainage.html").write_text(
        source.replace("/*THEME*/", theme).replace(
            "/*DATA*/", json.dumps(payload, separators=(",", ":"), allow_nan=False)
        )
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
