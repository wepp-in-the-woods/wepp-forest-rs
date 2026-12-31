"""Check the batch used in RS5 against its independently extracted unit files."""

import json
from pathlib import Path

from wepppy.soils.forest_rs import coverage, evidence, kernel

root = Path("/rs5")
(path,) = (root / "cache/survey-v2").glob("*.json")
expected = json.loads((root / "units.json").read_bytes())
meta = json.loads(Path("/opt/survey/metadata.json").read_bytes())
assert evidence.digest(meta) == evidence.METADATA
body = json.loads(path.read_bytes())["body"]
keys = expected["source"].keys()
tables = evidence.verify(meta, keys, body)
assert coverage._sources(tables) == expected["source"]
frozen = coverage.catalog("/opt/catalog", kernel())
catalog = (frozen.pool, frozen.identity)
for batch in [[tables], list(reversed(expected["source"].values()))]:
    actual = coverage.resolve(batch, catalog, keys)
    assert actual == coverage.Units(**expected)
for wrong in [[], [tables, tables]]:
    try:
        coverage.resolve(wrong, catalog, keys)
    except ValueError:
        continue
    raise AssertionError("Accepted missing or duplicate survey responses")
proxy = coverage.resolve([], catalog, set())
assert set(proxy.records) == {coverage.GAP}
print(f"Verified {len(keys)} survey records and explicit unmapped fallback")
