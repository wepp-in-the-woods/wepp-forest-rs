"""Render a standalone report from verified tables and archived station histories."""

import json
import re
import sys
import zlib
from base64 import b64decode, b64encode
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent
FIT = PACKAGE / "calibration"
BASIN = PACKAGE / "basin"
S12 = PACKAGE.parent / "20261223_blackwood_diagnosis/calibrated"


def archived(path):
    html = path.read_text()
    text = re.search(
        r'<script id="data" type="application/octet-stream">([^<]+)', html
    )[1]
    return json.loads(zlib.decompress(b64decode(text)))


def payload(results):
    # The fitted hill passes are byte-identical to the 16 station-only runs.
    station = archived(FIT / "fit.html")
    data = {
        k: v
        for k, v in station.items()
        if k.startswith(("hill", "site")) or k in ("pairs", "date", "stations")
    }
    for table in (
        "audit",
        "floods",
        "flood_errors",
        "events",
        "grids",
        "loads",
        "means",
        "phase",
        "runs",
        "scores",
        "transfer",
        "sediment",
        "water",
        "years",
    ):
        df = pd.read_csv(results / f"{table}.csv")
        data[table] = df.astype(object).where(df.notna(), None).to_dict("records")
    flow = pd.read_csv(results / "daily.csv", index_col="date")
    for folder, name in [(S12, "daily"), (BASIN, "daily"), (BASIN, "partition")]:
        x = pd.read_csv(folder / (name + ".csv"), index_col="date")
        assert flow.index.equals(x.index)
        if name == "partition":
            x = x[["F_swe"]]
        if folder == BASIN:
            x = x.rename(columns={"HD": "ZD", "HS": "ZS"})
        flow = flow.join(x)
    assert flow.index.tolist() == data["date"] and flow.notna().all().all()
    data["flow"] = flow.to_dict("list")
    data["m3PerMm"] = (
        pd.read_csv(
            PACKAGE.parent / "20261222_s8_blackwood/calibration/areas.csv"
        ).area_m2.sum()
        / 1000
    )
    packed = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
    return b64encode(zlib.compress(packed, 9)).decode()


def render(results, dest):
    def join(paths):
        return "\n".join(p.read_text() for p in paths)

    style = join(
        [
            PACKAGE.parents[2] / "tools/pages/theme.css",
            PACKAGE / "report.css",
            BASIN / "phase.css",
            FIT / "fit.css",
            HERE / "style.css",
        ]
    )
    script = join(
        [
            HERE / "app.js",
            PACKAGE / "charts.js",
            FIT / "map.js",
            FIT / "observations.js",
            HERE / "flow.js",
            HERE / "snow.js",
            HERE / "storms.js",
        ]
    )
    geography = json.loads((FIT / "locations.json").read_text())
    geography["relief"] = (
        "data:image/jpeg;base64,"
        + b64encode((FIT / "relief.jpg").read_bytes()).decode()
    )
    page = (HERE / "viewer.html").read_text()
    dest.write_text(
        page.replace("/*STYLE*/", style)
        .replace("/*SCRIPT*/", script)
        .replace("__GEOGRAPHY__", json.dumps(geography, separators=(",", ":")))
        .replace("__PAYLOAD__", payload(results))
    )
    print(dest, dest.stat().st_size)


if __name__ == "__main__":
    render(*map(Path, sys.argv[1:]))
