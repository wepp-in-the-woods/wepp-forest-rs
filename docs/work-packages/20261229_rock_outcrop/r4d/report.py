"""Generate the offline R4d viewer from verified observations."""

import json
import sys
from pathlib import Path

from analyze import HERE, rows, verify


def build(root, target):
    verify(root)
    tables = [
        "summary",
        "pairs",
        "per_hill",
        "cases",
        "annual",
        "hills",
        "routes",
        "legacy",
    ]
    data = {name: rows(root / (name + ".csv")) for name in tables}
    data["csv"] = {name: (root / (name + ".csv")).read_text() for name in tables}
    data["builds"] = json.loads((root / "builds.json").read_text())
    payload = json.dumps(data, separators=(",", ":"), allow_nan=False).replace(
        "<", "\\u003c"
    )
    css = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    target.write_text(
        (HERE / "viewer.html")
        .read_text()
        .replace("@@STYLE@@", css)
        .replace("@@DATA@@", payload)
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
