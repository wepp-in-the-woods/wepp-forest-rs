"""Generate a self-contained Blackwood calibration report with the frozen response profiles."""

import argparse
import json
import zlib
from base64 import b64encode
from pathlib import Path

import pandas as pd
from evidence import evidence
from run import HERE

BASIN = HERE.parent / "basin"

S13 = HERE.parent


def records(df):
    return df.astype(object).where(df.notna(), None).to_dict("records")


def payload(root):
    data = evidence(root)
    for name in [
        "optima",
        "convergence",
        "response",
        "sensitivity",
        "stations",
        "balances",
    ]:
        df = pd.read_csv(
            root / (name + ".csv"),
            converters={"value_c": float}
            if name not in ("stations", "balances")
            else None,
        )
        if name == "response":
            df = df[[k for k in df if k[0].isalpha()]]
        data[name] = records(df)
    compressed = zlib.compress(
        json.dumps(data, allow_nan=False, separators=(",", ":")).encode(), 9
    )
    return b64encode(compressed).decode()


def render(root, dest):
    page = (HERE / "viewer.html").read_text()
    css = "\n".join(
        p.read_text()
        for p in [
            S13.parents[2] / "tools/pages/theme.css",
            S13 / "report.css",
            BASIN / "phase.css",
            HERE / "fit.css",
        ]
    )
    js = "\n".join(
        p.read_text()
        for p in [
            HERE / "app.js",
            S13 / "charts.js",
            HERE / "profile.js",
            HERE / "observations.js",
            HERE / "map.js",
        ]
    )
    geography = json.loads((HERE / "locations.json").read_text())
    geography["relief"] = (
        "data:image/jpeg;base64,"
        + b64encode((HERE / "relief.jpg").read_bytes()).decode()
    )
    dest.write_text(
        page.replace("/*STYLE*/", css)
        .replace("/*SCRIPT*/", js)
        .replace("__GEOGRAPHY__", json.dumps(geography, separators=(",", ":")))
        .replace("__PAYLOAD__", payload(root))
    )
    print(dest, dest.stat().st_size)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("dest", type=Path)
    a = p.parse_args()
    render(a.root, a.dest)
