"""Build the R4c offline reader comparison from the verified CSVs."""

import json
import sys
from pathlib import Path

from check import read, verify

HERE = Path(__file__).resolve().parent


def build(root, target):
    verify(root)
    data = {}
    for name in ["clean_days", "annual", "admission", "carryover", "routes"]:
        path = root / f"{name}.csv"
        data[name] = read(path)
        data[name + "Csv"] = path.read_text()
    css = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    encoded = json.dumps(data, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    target.write_text(
        (HERE / "viewer.html")
        .read_text()
        .replace("@@STYLE@@", css)
        .replace("@@DATA@@", encoded)
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
