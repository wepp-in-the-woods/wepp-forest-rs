"""Regenerate the standalone D7a1 report using the D7a plot and export components."""

import base64
import gzip
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
D7 = HERE.parent / "d7a"
TABLES = (
    "observed",
    "results",
    "monthly",
    "years",
    "daily",
    "half",
    "storms",
    "floods",
    "panel",
    "sweep",
    "soils",
    "by_soil",
    "sensitivity",
    "closure",
    "verification",
    "checks",
    "survey_checks",
)


def build(root):
    data = {
        name: json.loads(
            pd.read_csv(root / f"{name}.csv").to_json(
                orient="records", double_precision=12
            )
        )
        for name in TABLES
    }
    assert len(data["daily"]) == 16802 and len(data["sweep"]) == 273
    assert (
        len(data["checks"]) == len(data["survey_checks"]) == 601
        and len(data["verification"]) == 36
    )
    raw = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
    payload = base64.b64encode(gzip.compress(raw, mtime=0)).decode()
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    css = (
        (D7 / "viewer.html")
        .read_text()
        .split("__THEME__", 1)[1]
        .split("</style>", 1)[0]
    )
    js = (D7 / "charts.js").read_text()
    plot = (
        js[: js.index("let data,")]
        + js[js.index("function opts") : js.index("const pair =")]
        + js[js.index("function chart") : js.index("function fit()")]
    )
    html = (
        (HERE / "viewer.html")
        .read_text()
        .replace("__CSS__", theme + css)
        .replace("__SCRIPT__", plot + (HERE / "plots.js").read_text())
        .replace("__DATA__", payload)
    )
    (root / "groundwater.html").write_text(html)


if __name__ == "__main__":
    build(HERE)
