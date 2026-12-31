"""Build the self-contained Blackwood report from verified reductions."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd
from cases import HERE


def records(x):
    return json.loads(
        x.to_json(orient="records", date_format="iso", double_precision=10)
    )


def build(root, w):
    keys = [
        "hills",
        "phase",
        "scores",
        "headroom",
        "daily",
        "season",
        "cycle",
        "budget",
        "years",
        "common_season",
        "common_cycle",
        "common_budget",
        "common_years",
        "grids",
        "stations",
        "floods",
        "pools",
        "storms",
        "blocks",
        "closure",
        "screens",
        "layers",
    ]
    data = {key: records(pd.read_csv(root / f"{key}.csv")) for key in keys}
    for key in ("components", "timing", "intensity", "response", "leverage"):
        data[key] = records(pd.read_csv(HERE / "prism" / f"{key}.csv"))
    weather = w / "weather"
    data["rain"] = records(pd.read_csv(weather / "precip.csv"))
    x = pd.read_csv(weather / "precip_daily.csv")
    data["rainfall"] = records(
        x.rename(
            columns={
                "Daymet deck": "deck",
                "PRISM interpolated": "prism",
                "PRISM nearest": "nearest",
            }
        )
    )
    sites = pd.read_parquet((root if root != HERE else w) / "site_curves.parquet").loc[
        "1982":"2025"
    ]
    assert sites.index.equals(pd.date_range("1982-01-01", "2025-12-31"))
    data["sites"] = {
        k: json.loads(v.round(2).to_json(orient="values", date_format="iso"))
        for k, v in sites.items()
    }
    assert len(data["daily"]) == 16802 and len(data["rainfall"]) == 16436
    raw = json.dumps(data, allow_nan=False, separators=(",", ":")).encode()
    payload = base64.b64encode(gzip.compress(raw, mtime=0)).decode()
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    html = (
        (HERE / "viewer.html")
        .read_text()
        .replace("__THEME__", theme)
        .replace("__SCRIPT__", (HERE / "charts.js").read_text())
        .replace("__DATA__", payload)
    )
    (root / "blackwood.html").write_text(html)


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    build(w / "test_only" if sys.argv[2:] == ["--preview"] else HERE, w)
