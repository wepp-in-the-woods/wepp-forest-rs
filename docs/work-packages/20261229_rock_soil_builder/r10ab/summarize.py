"""Check the independent replays and aggregate reported survey acres, not a land-area estimate."""

import argparse
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path

from spatial import STATES


def summarize(geo, forward, reverse, out):
    checks = json.loads((forward / "checks.json").read_bytes())
    assert checks == json.loads((reverse / "checks.json").read_bytes())
    support = {r["mukey"]: r for r in csv.DictReader((geo / "support.csv").open())}
    assert len(support) == 331762
    totals = defaultdict(lambda: [0, 0, 0, 0])
    equivalents = defaultdict(float)
    examples = {}
    for name in sorted(checks.keys() - {"spatial"}):
        raw = (forward / name).read_bytes()
        assert raw == (reverse / name).read_bytes()
        for line in raw.splitlines():
            r = json.loads(line)
            key = r["mukey"]
            meta = support.pop(key)
            assert r["areasymbol"] == meta["survey"]
            state = r["areasymbol"][:2]
            acres = int(meta["acres"] or 0)
            labels = {"all", *r["reasons"]}
            if not r["reasons"]:
                labels.add("no_flags")
            if r["substitute"]:
                labels.add("donor_" + r["substitute"]["scope"])
            if r["unidentified_pct"]:
                labels.add("unidentified_area")
            if r["bedrock_pct"]:
                labels.add("outcrop")
            if r["rock_pct"] == 100:
                labels.add("fully_exposed")
            elif r["leader"]:
                labels.add("unit_leader")
            else:
                assert r["substitute"]
            if r["rubble_pct"]:
                labels.add("rubble")
            if r["k_mm_h"] == 0:
                labels.add("zero_boundary_k")
            if key in {
                "61718",
                "61829",
                "61859",
                "1652136",
                "464804",
                "1689919",
                "49315",
                "52232",
            }:
                examples[key] = r
            for domain in (
                ["national", "conus", state] if state in STATES else ["national"]
            ):
                for label in (
                    labels
                    if len(domain) > 2
                    else ["all", "profile_proxy"]
                    if r["substitute"]
                    else ["all"]
                ):
                    count = totals[domain, label]
                    count[0] += 1
                    count[1] += acres
                    count[2] += int(not meta["acres"])
                    count[3] += int(meta["polygons"] == "0")
                if len(domain) > 2:
                    for field in [
                        "bedrock_pct",
                        "rubble_pct",
                        "rock_pct",
                        "unidentified_pct",
                    ]:
                        equivalents[domain + "_" + field] += acres * r[field] / 100
    assert not support and ("conus", "all") in totals
    out.mkdir(exist_ok=True)
    with (out / "inventory.csv").open("w") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(
            [
                "scope",
                "finding",
                "units",
                "reported_acres",
                "units_missing_acres",
                "units_without_geometry",
            ]
        )
        for (d, f), values in sorted(totals.items()):
            w.writerow([d, f, *values])
    cases = json.loads((geo / "footprints.json").read_bytes())
    assert {x["label"] for x in cases[:49]} == STATES
    assert all(len(x["weights"]) > 1 for x in cases[:49])
    with (out / "boundaries.csv").open("w") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(
            [
                "case",
                "longitude",
                "latitude",
                "map_units",
                "area_m2",
                "gap_m2",
                "bedrock_m2",
                "rubble_m2",
                "mineral_m2",
                "effective_armored_pct",
                "source",
            ]
        )
        for i, x in enumerate(cases, 1):
            root = forward / "spatial"
            receipt = json.loads((root / f"p{i}.base.evidence.json").read_bytes())
            (row,) = receipt["footprints"]
            (ofe,) = json.loads((root / f"p{i}.soil.yaml").read_bytes())["ofes"]
            fraction = ofe["rock_area_fraction"]
            assert (
                abs(row["bedrock_m2"] + row["rubble_m2"] / 2 - fraction * x["area"])
                < 1e-7
            )
            assert abs(row["mineral_m2"] + fraction * x["area"] - x["area"]) < 1e-7
            gap = row["weights_m2"].get("unmapped", 0)
            if x["label"] == "unmapped":
                assert gap == 100 and ofe["source_key"] == "unmapped"
            if x["label"] == "mixed":
                assert abs(fraction - 0.392) < 1e-12
            if x["label"] == "R10":
                assert fraction == 0.05
            if x["label"] == "northern edge":
                assert 0 < gap < x["area"]
            w.writerow(
                [
                    x["label"],
                    x.get("lon"),
                    x.get("lat"),
                    len(x["weights"]),
                    x["area"],
                    gap,
                    row["bedrock_m2"],
                    row["rubble_m2"],
                    row["mineral_m2"],
                    fraction * 100,
                    ofe["source_key"],
                ]
            )
    result = {
        "examples": examples,
        "equivalent_acres": equivalents,
        "hashes": {
            str(f.name): hashlib.sha256(f.read_bytes()).hexdigest()
            for f in [
                geo / "footprints.json",
                geo / "support.csv",
                forward / "checks.json",
            ]
        },
    }
    (out / "results.json").write_text(
        json.dumps(result, sort_keys=True, indent=2) + "\n"
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("geo", "forward", "reverse", "out"):
        p.add_argument(key, type=Path)
    a = p.parse_args()
    summarize(a.geo, a.forward, a.reverse, a.out)
