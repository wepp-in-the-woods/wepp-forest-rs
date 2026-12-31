"""Exercise the GW3 native corpus with the new watershed identifiers."""

import hashlib
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

GW = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GW / "gw3"))
import qualify

if not __debug__:
    raise SystemExit("Enable assertions")
binary = Path(sys.argv[1]).resolve()
root = qualify.ROOT
assert (
    hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest()
    == "d1ca4a34b1b109051cbc63b6c2cf4f016f2d6f49745873beed8071bfd9e8c4f2"
)
for name, digest in qualify.M["assets"].items():
    assert hashlib.sha256((root / name).read_bytes()).hexdigest() == digest
current = json.loads((GW / "gw7a/ids.json").read_bytes())
for name in ("hill", "projection", "ledger", "receipt"):
    assert current[name] == qualify.IDS[name]
qualify.IDS = current
qualify.readers()
with TemporaryDirectory() as tmp:
    qualify.publish(binary, Path(tmp), qualify.capabilities(binary))
