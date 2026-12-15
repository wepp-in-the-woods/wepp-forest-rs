"""Recreate the archived 13-year Blackwood control used in the paired studies."""

import hashlib
import sys
from pathlib import Path

from simulate import MANIFEST

src = Path("/wc1/runs/th/throbbing-sylvan/wepp/runs")
base = Path(sys.argv[1])
runs = base / "runs"
runs.mkdir(parents=True)
manifest = []
for path in sorted(src.iterdir()):
    if path.suffix not in [
        ".txt",
        ".sol",
        ".cli",
        ".slp",
        ".man",
        ".run",
        ".inp",
        ".str",
        ".chn",
        ".imp",
    ]:
        continue
    data = path.read_bytes()
    if path.suffix == ".run":
        text = data.decode().strip().replace(".pass.dat", ".hbp")
        for name in ["pass", "initcond"]:
            text = text.replace(f"../output/{name}_pw0.txt\n", "")
        text = text.replace(
            "pw0.str\npw0.chn\npw0.man", "No\npw0.str\npw0.chn\npw0.imp\npw0.man"
        )
        lines = text.replace("\n\nYes\n", "\nYes\n").splitlines()
        j = -1 if path.name == "pw0.run" else -2
        assert lines[j] == "44"
        lines[j] = "13"
        data = ("\n".join(lines) + "\n").encode()
    (runs / path.name).write_bytes(data)
    manifest.append(f"{hashlib.sha256(data).hexdigest()}  {path.name}\n")
checksums = "".join(manifest).encode()
assert hashlib.sha256(checksums).hexdigest() == MANIFEST
(base / "checksums").write_bytes(checksums)
