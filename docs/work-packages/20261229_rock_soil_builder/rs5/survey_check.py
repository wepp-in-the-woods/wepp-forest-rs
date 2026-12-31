"""Cross-check served, cached, source and catalog tables on a private R7 instance."""

import json
import runpy
import sqlite3
import sys
from pathlib import Path

root, db, module = map(Path, sys.argv[1:])
api = runpy.run_path(str(module))
reference = runpy.run_path(
    str(Path(__file__).resolve().parents[2] / "20261229_rock_outcrop/r6/survey.py")
)
units = json.loads((root / "units.json").read_bytes())
url = "http://127.0.0.1:45829"
meta = api["_fetch"](url + "/v2/metadata")
keys = sorted(units["source"], key=int)
with sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True) as conn:
    expected, body = reference["project"](conn, dict(meta, mukeys=keys))
assert expected == meta
calls = []


def fetch(url, payload=None):
    calls.append(url.split("/")[-1])
    return api["_fetch"](url, payload)


for order in [keys, keys[::-1]]:
    groups = api["acquire"](url, order, root / "cache", units["identity"], fetch)
    assert groups == [body["tables"]]
assert calls == ["metadata", "survey", "metadata"]
for table, (pk, _, _) in reference["LOOKUPS"].items():
    merged = {}
    for src in units["source"].values():
        for row in src[table]:
            assert merged.setdefault(row[pk], row) == row
    assert (
        sorted(merged.values(), key=lambda row: int(row[pk])) == body["tables"][table]
    )
api["publish"](
    root / "survey.json",
    {
        "counts": body["counts"],
        "calls": calls,
        "digest": api["digest"](body),
        "catalog": units["identity"],
    },
)
