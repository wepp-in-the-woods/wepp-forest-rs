"""Build the standalone report from committed reductions and existing D7a styles."""

import base64
import gzip
import json
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
D7 = HERE.parent / "d7a"


def build():
    data = {}
    for basin, n in [("blackwood", 16802), ("cedar", 8766)]:
        data[basin] = tables = {}
        for f in sorted((HERE / basin).glob("*.csv")):
            df = pd.read_csv(f)
            tables[f.stem] = json.loads(
                df.to_json(orient="records", double_precision=12)
            )
        assert len(tables["daily"]) == n
        assert len(tables["hills"]) == (601 if basin == "blackwood" else 864)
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
    plot = plot.replace("Blackwood-${name}", "D7b-${name}")
    html = (
        (HERE / "viewer.html")
        .read_text()
        .replace("__CSS__", theme + css)
        .replace("__SCRIPT__", plot + (HERE / "plots.js").read_text())
        .replace("__DATA__", payload)
    )
    (HERE / "boundary.html").write_text(html)


if __name__ == "__main__":
    build()
