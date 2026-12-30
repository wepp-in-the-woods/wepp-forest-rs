"""Create private sidecars for the separately reviewed correction."""

import json
import os
import subprocess
import sys
from pathlib import Path

from hills import sha

x = Path(os.environ["X"])
revision = subprocess.check_output(["git", "rev-parse", sys.argv[1]], text=True).strip()
subprocess.run(
    [
        "git",
        "diff",
        "--exit-code",
        revision,
        "--",
        "src",
        "third_party",
        "Cargo.toml",
        "Cargo.lock",
    ],
    check=True,
)
digest = (x / "retry.sha").read_text().strip()
assert digest == sha(x / "retry")
(x / "retry.revision").write_text(revision + "\n")
for name, role in [("retry", "watershed"), ("retry_hill", "hillslope")]:
    path = x / name
    if not path.exists():
        path.hardlink_to(x / "retry")
    assert sha(path) == digest
    features = json.loads(subprocess.check_output([path, "capabilities", "--json"]))
    receipt = {
        "schema": "wepp-binary-release-metadata-v1",
        "binary_name": name,
        "binary_role": role,
        "source_commit": revision,
        "source_repo": "wepp-in-the-woods/wepp-forest-rs",
        "sha256": digest,
        "validation": {"status": "candidate"},
        "features": features,
    }
    (x / (name + ".json")).write_text(json.dumps(receipt, sort_keys=True) + "\n")
