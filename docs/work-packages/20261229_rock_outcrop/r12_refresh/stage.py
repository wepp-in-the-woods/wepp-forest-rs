"""Prepare only the private R11 image context copied to fresh scratch."""

import json
import shutil
import sys
from hashlib import sha256
from pathlib import Path

if not __debug__:
    raise SystemExit("Enable assertions")
archive, proof, image = map(Path, sys.argv[1:])
pins = image / "r11-runtime.json"
assert (
    pins.read_bytes()
    == (Path(__file__).resolve().parents[1] / "r11/inventory.json").read_bytes()
)
data = json.loads(pins.read_bytes())
inv = data["inventory"]
manifest = json.loads(proof.read_bytes())
commit = (archive / "retry.revision").read_text().strip()
assert commit == "5c7f9717a4fdecc20868b7834fbc45b3a9066078"
inv["forest_tag"] = "r12-local"
inv["forest"].update(commit=commit, sha256=manifest["retry"])
for suffix, role, field in [
    ("", "watershed", "watershed_metadata"),
    ("_hill", "hillslope", "hill_metadata"),
]:
    src = archive / ("retry" + suffix)
    target = image / "r9" / ("forest" + suffix)
    raw = src.with_suffix(".json").read_bytes()
    assert sha256(raw).hexdigest() == manifest[src.name + ".json"]
    info = json.loads(raw)
    assert info["sha256"] == sha256(src.read_bytes()).hexdigest() == manifest["retry"]
    assert (
        info["binary_role"] == role
        and info["source_commit"] == commit
        and info["binary_name"] == src.name
    )
    dest = target.with_suffix(".json")
    assert json.loads(dest.read_bytes())["features"] == info["features"]
    info.update(binary_name=target.name, release_tag=inv["forest_tag"])
    shutil.copy2(src, target)
    dest.write_text(json.dumps(info, sort_keys=True) + "\n")
    inv[field] = sha256(dest.read_bytes()).hexdigest()
pins.write_text(json.dumps(data, indent=2) + "\n")
