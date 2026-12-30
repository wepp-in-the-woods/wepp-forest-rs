"""Read mineral selection directly from an R7 staged soil and its adjacent receipt."""

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path


def records(path):
    raw = path.read_bytes()
    receipt = json.loads(path.with_suffix(".evidence.json").read_bytes())
    if (
        receipt["schema"] != "forest-evidence-v1"
        or receipt["base_sha256"] != hashlib.sha256(raw).hexdigest()
    ):
        raise ValueError("Receipt does not match the staged R7 soil")
    yield [
        "ofe",
        "survey",
        "mukey",
        "mapped_m2",
        "profile_unit",
        "cokey",
        "share_pct",
        "material",
        "decision",
        "reason",
        "donor_cokey",
    ]
    for i, (ofe, footprint) in enumerate(
        zip(json.loads(raw)["ofes"], receipt["footprints"], strict=True), start=1
    ):
        source = footprint["leader"]
        if source is not None and source != ofe["source_key"]:
            raise ValueError(f"OFE {i} has a different source key")
        for key, area in footprint["weights_m2"].items():
            unit = receipt["units"][key]
            for c in unit["components"]:
                if c["cokey"] == unit["leader"]:
                    decision = "selected" if source == key else "other_unit_leader"
                elif c.get("excluded"):
                    decision = "excluded"
                else:
                    decision = "other"
                reason = c.get("issues") or [c.get("excluded", "")]
                donor = c.get("completion") or c.get("substitute") or {}
                yield [
                    i,
                    unit["areasymbol"],
                    key,
                    area,
                    source,
                    c["cokey"],
                    c["pct"],
                    c["material"],
                    decision,
                    " | ".join(reason),
                    donor.get("cokey"),
                ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("soil", type=Path)
    args = parser.parse_args()
    csv.writer(sys.stdout, lineterminator="\n").writerows(records(args.soil))
