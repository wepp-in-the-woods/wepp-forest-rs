"""Generate the self-contained Cedar decision report from R5 tables."""

import csv
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def build(root, dest):
    data = {p.stem: p.read_text() for p in sorted(root.glob("*.csv"))}
    assert len(data) == 14
    theme = (HERE.parents[3] / "tools/pages/theme.css").read_text()
    tables = {
        k: list(csv.DictReader(v.splitlines()))
        for k, v in data.items()
        if k not in ("survey", "cover", "costs", "audit")
    }
    payload = json.dumps(
        {"raw": data, "tables": tables}, ensure_ascii=False, separators=(",", ":")
    ).replace("<", "\\u003c")
    dest.write_text(
        (HERE / "viewer.html")
        .read_text()
        .replace("@@STYLE@@", theme)
        .replace("@@DATA@@", payload)
    )


if __name__ == "__main__":
    build(*map(Path, sys.argv[1:]))
