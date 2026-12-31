"""Independently check source signals, shares and retained depth against the frozen national run."""

import argparse
import hashlib
import json
import multiprocessing
from collections import Counter, defaultdict
from pathlib import Path

import forest_soils


def check_source(raw, unit, counts):
    parts = {c["cokey"]: c for c in unit["components"]}
    assert len(parts) == len(raw["component"])
    evidence = defaultdict(set)
    limits = defaultdict(list)
    textures = defaultdict(set)
    for row in raw["chtexturegrp"]:
        textures[row["chkey"]].add((row["texture"] or "").upper())
    for row in raw["corestrictions"]:
        if row["reskind"] in {"Lithic bedrock", "Paralithic bedrock", "Densic bedrock"}:
            k, d = row["cokey"], row["resdept_r"]
            if d == 0:
                evidence[k].add("contact")
            elif d and d > 0:
                limits[k].append(d)
    for row in raw["chorizon"]:
        k, d = row["cokey"], row["hzdept_r"]
        name = (row["hzname"] or "").lstrip("0123456789")
        codes = textures[row["chkey"]]
        signals = set()
        if row["desgnmaster"] == "R" or name.startswith(("R", "Cr")):
            signals.add("designation")
        if codes & {"BR", "WB", "UWB"}:
            signals.add("texture")
        if d == 0:
            evidence[k].update(signals)
            if "FRAG" in codes:
                evidence[k].add("fragments")
        elif d and d > 0 and signals:
            limits[k].append(d)
    for c in raw["component"]:
        k = c["cokey"]
        name = (c["compname"] or "").lower().strip()
        if name in {"rock outcrop", "rubble land", "talus", "rubbleland", "lava flows"}:
            evidence[k].add("identity")
        p = parts[k]
        counts["components"] += 1
        assert p["pct"] == c["comppct_r"]
        if p["pct"] == 0:
            assert p["effective_pct"] == 0
        if evidence[k]:
            counts["with_direct_signal"] += 1
            assert p["material"] in ("outcrop", "rubble"), (k, name, evidence[k])
            if p["pct"] != 0:
                assert p["effective_pct"] > 0 and unit["rock_pct"] > 0
                counts["positive_or_unknown"] += 1
                if len(evidence[k]) == 1:
                    counts["one_direct_signal"] += 1
        if p["material"] in ("outcrop", "rubble"):
            assert not ({"completion", "estimates"} & p.keys()) and unit["leader"] != k
        if unit["leader"] == k or (unit["substitute"] or {}).get("recipient") == k:
            if limits[k]:
                assert unit["mineral"]["layers"][-1]["bottom_mm"] <= 10 * min(limits[k])
                counts["bounded_winners"] += 1
            if (
                p["boundary_um_s"] == 0
                and p["contact_cm"]
                and unit["mineral"]["layers"][-1]["bottom_mm"] == 10 * p["contact_cm"]
            ):
                assert unit["mineral"]["bottom_boundary"]["conductivity_mm_h"] == 0
                counts["retained_zero_contact"] += 1
    counts["units"] += 1


def check(name):
    counts = Counter()
    text = (args.src / name).read_text()
    found = json.loads(pool.derive(text))
    stored = {
        r["mukey"]: r
        for r in map(json.loads, (args.run / name).read_text().splitlines())
    }
    assert found.keys() == stored.keys()
    for line in text.splitlines():
        raw = json.loads(line)
        key = raw["mapunit"][0]["mukey"]
        unit = found[key]
        for field, value in stored[key].items():
            if field not in ("depth_mm", "k_mm_h"):
                assert unit[field] == value
        check_source(raw, unit, counts)
    return counts


if __name__ == "__main__":
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("src", type=Path)
    a.add_argument("run", type=Path)
    args = a.parse_args()
    parts = json.loads((args.src / "manifest.json").read_bytes())["parts"]
    pool = forest_soils.SurveyCatalog.continental()
    for name, expected in parts.items():
        raw = (args.src / name).read_bytes()
        assert hashlib.sha256(raw).hexdigest() == expected
        pool.add(raw.decode())
    assert pool.freeze() == 331762
    with multiprocessing.get_context("fork").Pool(10) as jobs:
        result = sum(jobs.map(check, parts), Counter())
    print(json.dumps(result, sort_keys=True, indent=2))
