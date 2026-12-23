"""Render a separate, self-contained phase report using the archived S13 series."""

import argparse
import hashlib
import json
import re
import zlib
from base64 import b64decode, b64encode
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
S13 = HERE.parent
THEME = S13.parents[2] / "tools/pages/theme.css"


def payload(basin):
    archive = (S13 / "blackwood.html").read_bytes()
    blob = re.search(
        rb'<script id="data" type="application/octet-stream">([^<]+)', archive
    )[1]
    saved = json.loads(zlib.decompress(b64decode(blob)))
    data = {key: saved[key] for key in ("flow", "pairs")}
    dates = pd.Series(data["flow"]["date"])
    data["years"] = [{k: r[k] for k in ("site", "hill", "wy")} for r in saved["years"]]
    for pair in data["pairs"]:
        for prefix, fields in [
            ("site", ["obs_swe", "obs_depth", "WTEQ", "SNWD"]),
            ("hill", ["D_swe", "S_swe", "F_swe", "D_depth", "S_depth"]),
        ]:
            name = prefix + str(pair[prefix])
            data[name] = {k: saved[name][k] for k in fields}
    tables = {}
    for name in [
        "scores",
        "means",
        "stations",
        "grids",
        "floods",
        "water",
        "sediment",
        "audit",
        "conditions",
    ]:
        df = pd.read_csv(HERE / f"{name}.csv")
        tables[name] = df.astype(object).where(df.notna(), None).to_dict("records")
    for name in ["daily", "partition"]:
        df = pd.read_csv(HERE / f"{name}.csv")
        assert df.pop("date").equals(dates)
        assert df.notna().all().all()
        tables[name] = df.to_dict("list")
    for entry in (HERE / "stations.sha256").read_text().splitlines():
        digest, name = entry.split()
        path = basin / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Station history differs from the basin replay: {path}")
        days = pd.read_csv(path).query("date >= '1982-01-01'").reset_index(drop=True)
        assert days.date.equals(dates)
        tables[path.stem] = days[["swe", "depth"]].to_dict("list")
    data["areaPerMm"] = (
        pd.read_csv(
            S13.parent / "20261222_s8_blackwood/calibration/areas.csv"
        ).area_m2.sum()
        / 1000
    )
    data["phase"] = tables
    blob = json.dumps(data, allow_nan=False, separators=(",", ":")).encode()
    return b64encode(zlib.compress(blob, level=9)).decode()


def render(basin, dest):
    page = (HERE / "viewer.html").read_text()
    script = "\n".join(
        path.read_text()
        for path in [
            HERE / "app.js",
            S13 / "charts.js",
            HERE / "phase.js",
            HERE / "compare.js",
        ]
    )
    page = page.replace("/*THEME*/", THEME.read_text()).replace(
        "/*REPORT*/", (S13 / "report.css").read_text()
    )
    page = page.replace("/*PHASE*/", (HERE / "phase.css").read_text()).replace(
        "/*SCRIPT*/", script
    )
    dest.write_text(page.replace("__PAYLOAD__", payload(basin)))
    print(f"{dest} ({dest.stat().st_size:,} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("basin", type=Path)
    parser.add_argument("html", type=Path)
    args = parser.parse_args()
    render(args.basin, args.html)
