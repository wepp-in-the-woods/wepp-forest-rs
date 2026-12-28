"""Build the offline Cedar comparison with the D7a chart and site styling."""

import base64
import gzip
import json
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
D7 = HERE.parents[1] / "d7a"


def build(folder, path):
    data = {}
    for f in sorted(folder.glob("*.csv")):
        df = pd.read_csv(f)
        data[f.stem] = json.loads(df.to_json(orient="records", double_precision=12))
    assert len(data["daily"]) == 8766 and len(data["summary"]) == 8
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
    theme = (HERE.parents[4] / "tools/pages/theme.css").read_text()
    css = (
        (D7 / "viewer.html")
        .read_text()
        .split("__THEME__", 1)[1]
        .split("</style>", 1)[0]
    )
    js = (D7 / "charts.js").read_text()
    plots = (
        js[: js.index("let data,")]
        + js[js.index("function opts") : js.index("const pair =")]
        + js[js.index("function chart") : js.index("function fit()")]
    )
    html = (
        (HERE / "viewer.html")
        .read_text()
        .replace("__CSS__", theme + css)
        .replace(
            "__JS__",
            plots.replace("Blackwood-${name}", "Cedar-${name}")
            + (HERE / "plots.js").read_text(),
        )
        .replace("__DATA__", base64.b64encode(gzip.compress(payload, mtime=0)).decode())
    )
    path.write_text(html)


if __name__ == "__main__":
    if len(sys.argv) == 1:
        build(HERE / "results", HERE / "cedar.html")
    else:
        build(*map(Path, sys.argv[1:]))
