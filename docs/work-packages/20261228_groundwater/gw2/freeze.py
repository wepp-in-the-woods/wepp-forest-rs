"""Build a candidate GW2 manifest in scratch from the authoring index."""

import hashlib
import json
import sys
from pathlib import Path

from generate import HERE, LEGACY, PROFILE


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def freeze(root):
    files = json.loads((root / "index.json").read_bytes())
    for row in files:
        path = Path(row["path"])
        row["hill"] = int(path.stem[1:])
        profile = "interval" if path.parent.name == "mixed" else path.parent.name
        if path.parts[1] in ("legacy", "mixed"):
            row["legacy_profile"] = profile
        row["legacy_slots"] = (
            (1 if profile in ("daily1", "hourly1") else 732)
            if row["expect"] == "legacy-only"
            else 0
        )
    assets = [
        HERE / f
        for f in (
            "wire.json",
            "registry.json",
            "ids.json",
            "interfaces.json",
            "expected.json",
            "keys.json",
        )
    ]
    assets.extend(sorted((HERE / "controls").iterdir()))
    valid = [f"fixtures/valid/H{i}.hbp" for i in (1, 2, 3)]
    manifest = {
        "suite": json.loads((HERE / "ids.json").read_bytes())["suite"],
        "profile": PROFILE,
        "legacy_profiles": {
            name: dict(
                zip(("major", "minor", "producer", "day_minor"), fields, strict=True)
            )
            for name, fields in LEGACY.items()
        },
        "assets": {p.relative_to(HERE).as_posix(): digest(p) for p in assets}
        | {"fixtures/registry.bin": digest(root / "registry.bin")},
        "files": files,
        "networks": [
            {
                "case": "complete",
                "expected_ids": [1, 2, 3],
                "files": valid,
                "publish": True,
            },
            {
                "case": "dry",
                "expected_ids": [1],
                "files": ["fixtures/dry/H1.hbp"],
                "publish": True,
            },
            {
                "case": "mixed-last",
                "expected_ids": [1, 2, 3],
                "files": valid[:2] + ["fixtures/mixed/H3.hbp"],
                "publish": False,
            },
            {
                "case": "swapped",
                "expected_ids": [1, 2, 3],
                "files": [valid[1], valid[0], valid[2]],
                "publish": False,
            },
            {
                "case": "missing",
                "expected_ids": [1, 2, 3],
                "files": valid[:2],
                "publish": False,
            },
            {
                "case": "duplicate",
                "expected_ids": [1, 2, 3],
                "files": [*valid[:2], valid[1]],
                "publish": False,
            },
        ],
    }
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__":
    freeze(Path(sys.argv[1]))
