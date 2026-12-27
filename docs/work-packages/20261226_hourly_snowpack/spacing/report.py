"""Embed the plane, spacing and contributing hillslope results for offline use."""

import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent


def build(out):
    def table(name, columns):
        return pd.read_csv(out / f"{name}.csv", usecols=columns.split()).to_dict(
            "records"
        )

    data = {
        "year": table(
            "annual",
            "basin mode arm n et delivery lateral surface sept_deep jas_uptake jas_demand",
        ),
        "event": table(
            "events",
            "basin mode arm n start delivery lateral surface base opening_deep",
        ),
        "cell": table("cells", "basin mode arm n x_m jas_demand jas_uptake sept_deep"),
        "field": table(
            "hills",
            "basin mode arm hill start geometry delivery_change area length terminal_grade",
        ),
        "grid": table("grid", "year arm cells groups steps lateral returned"),
    }
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    template = (HERE / "viewer.html").read_text()
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False)
    (out / "spacing.html").write_text(
        template.replace("/*THEME*/", theme).replace("/*DATA*/", payload)
    )


if __name__ == "__main__":
    build(Path(sys.argv[1]))
