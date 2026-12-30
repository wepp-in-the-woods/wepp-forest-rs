"""Compare default API 2 against the signed-off national RS4 decisions."""

import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import forest_soils

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("src", type=Path)
parser.add_argument("baseline", type=Path)
args = parser.parse_args()
catalog = forest_soils.SurveyCatalog()
manifest = (args.src / "manifest.json").read_bytes()
parts = json.loads(manifest)["parts"]
for name, expected in parts.items():
    raw = (args.src / name).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == expected
    catalog.add(raw.decode())
assert catalog.freeze() == 331762


def compare(name):
    reference = json.loads((args.baseline / (name + ".json")).read_bytes())
    assert (
        reference["binary"]
        == "5e32c6c00dde9539cb9ef2fb28e743523e05eadbf7cbfcfe5e986e8099f660d9"
    )
    assert reference["manifest"] == hashlib.sha256(manifest).hexdigest()
    lines = (args.src / name).read_text().splitlines()
    digest = hashlib.sha256()
    for i in range(0, len(lines), 64):
        result = json.loads(catalog.derive("\n".join(lines[i : i + 64])))
        for r in result.values():
            digest.update(
                (json.dumps(r, separators=(",", ":"), allow_nan=False) + "\n").encode()
            )
    assert digest.hexdigest() == reference["sha256"], name
    return len(lines)


with ThreadPoolExecutor(8) as pool:
    print(sum(pool.map(compare, parts)), "identical decisions")
