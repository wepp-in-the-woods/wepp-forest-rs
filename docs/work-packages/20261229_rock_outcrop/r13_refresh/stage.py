"""Refresh a scratch copy of the private R12 image from the verified R13 builds."""

import json
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

if not __debug__:
    raise SystemExit("Run with assertions enabled")

image, forest, cligen = map(Path, sys.argv[1:])
here = Path(__file__).resolve().parent
pins = image / "r11-runtime.json"
assert pins.read_bytes() == (here.parent / "r12_refresh/inventory.json").read_bytes()
data = json.loads(pins.read_bytes())
inv = data["inventory"]


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def install(name, role, field, source, revision, checksum, tag):
    dest = image / "r9" / name
    sidecar = dest.with_suffix(".json")
    assert digest(sidecar) == inv[field]
    info = json.loads(sidecar.read_bytes())
    assert info["binary_name"] == name and info["binary_role"] == role
    assert digest(dest) == info["sha256"]
    assert digest(source) == checksum
    shutil.copy2(source, dest)
    assert digest(dest) == checksum
    if role == "climate":
        caps = subprocess.check_output([dest, "capabilities", "--json"], env={})
        assert sha256(caps).hexdigest() == info["capabilities_sha256"]
    info.update(sha256=checksum, source_commit=revision, release_tag=tag)
    sidecar.write_text(json.dumps(info, sort_keys=True) + "\n")
    inv[field] = digest(sidecar)


inv["forest_tag"] = "r13-local"
inv["forest"].update(
    commit="39382397689108e288342207c39ab581db890d2d",
    sha256="b82d8958ee8d5e2d410df2310fa3c3d7aeb392b5c2e581097e184dd74515f5b5",
)
for name, role, field in [
    ("forest", "watershed", "watershed_metadata"),
    ("forest_hill", "hillslope", "hill_metadata"),
]:
    install(
        name,
        role,
        field,
        forest,
        inv["forest"]["commit"],
        inv["forest"]["sha256"],
        inv["forest_tag"],
    )
inv.update(
    generator_commit="98ef98d69f13fe4d59a0dcbba6404a1694f596b7",
    generator_sha="2a8f84865313d1835a07e184757061d7f2764efc4c66c16558ebbb0ba5b9efd0",
)
install(
    "cligen",
    "climate",
    "generator_metadata",
    cligen,
    inv["generator_commit"],
    inv["generator_sha"],
    inv["generator_tag"],
)
pins.write_text(json.dumps(data, indent=2) + "\n")
