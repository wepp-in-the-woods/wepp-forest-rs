"""Validate all catalog partitions and publish bounded aggregates and witnesses."""

import csv
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
R = HERE.parents[1] / "20261229_rock_outcrop"


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def summarize(src, folder, native):
    dest = HERE / "results"
    dest.mkdir(exist_ok=True)
    manifest = json.loads((src / "manifest.json").read_text())
    stamp = {"binary": sha(native), "manifest": sha(src / "manifest.json")}
    assert sha(src / "donors.ndjson") == manifest["donor_sha256"]
    target = {
        row["mukey"]: row["basin"]
        for row in csv.DictReader((HERE.parent / "rs1/results/cases.csv").open())
    }
    for k in json.loads((R / "r6/request.json").read_text())["mukeys"][:-1]:
        target.setdefault(k, "R6")
    units, methods, materials, problems = Counter(), Counter(), Counter(), Counter()
    groups = {}
    first = {}
    parts = []
    alternatives = []
    gaps = Counter()
    first_excluded = {}
    exclusions = Counter()
    counts = Counter()
    controls = {}
    samples = []
    seen = set()
    rocks = 0
    empty = 0
    estimates = 0
    total_size = 0
    sha_all = hashlib.sha256()
    for name in manifest["parts"]:
        p = folder / name
        receipt = json.loads((folder / (name + ".json")).read_bytes())
        assert receipt == {**stamp, "sha256": sha(p)}, name
        sha_all.update((name + " " + receipt["sha256"] + "\n").encode())
        total_size += p.stat().st_size
        start = len(seen)
        for line in p.open():
            u = json.loads(line)
            k = u["mukey"]
            assert k not in seen, k
            seen.add(k)
            area = u["areasymbol"]
            state = u["status"]
            units[state] += 1
            problems.update(u["reasons"])
            for reason in u["reasons"]:
                first.setdefault(reason, k)
            if len(u["reasons"]) == 1:
                counts[u["reasons"][0]] += 1
            if k in target or k in first.values():
                controls[k] = u
            assert (state == "candidate") == (not u["reasons"])
            cs = u["components"]
            assert u["total_pct"] == sum(c["pct"] or 0 for c in cs)
            rock = u["rock_pct"]
            assert rock == sum(c["pct"] or 0 for c in cs if c["material"] == "outcrop")
            if state == "candidate":
                assert (
                    u["total_pct"] == 100
                    and 0 <= rock <= 100
                    and (rock == 100) == (u["mineral"] is None)
                ), k
                rocks += int(rock > 0)
                empty += int(rock == 100)
            base = u["mineral"]
            if base:
                top = 0
                assert base["bottom_boundary"]["conductivity_mm_h"] >= 0
                for layer in base["layers"]:
                    assert (
                        layer["bottom_mm"] > top and layer["vertical_ksat_mm_h"] >= 0
                    ), k
                    assert (
                        0
                        <= layer["prepared_wp_m3_m3"]
                        <= layer["prepared_fc_m3_m3"]
                        <= 1
                    ), k
                    assert 0 <= layer["rock_dry_mass_pct"] <= 100, k
                    top = layer["bottom_mm"]
                leader = next(c for c in cs if c["cokey"] == u["leader"])
                assert (
                    leader["contact_cm"] is None or top <= 10 * leader["contact_cm"]
                ), k
            if k in target:
                samples.append(
                    [
                        target[k],
                        area,
                        k,
                        state,
                        rock,
                        u["total_pct"],
                        u["leader"] or "",
                        top if base else "",
                        " | ".join(u["reasons"]),
                    ]
                )
            if state == "candidate" and base:
                excluded = [c for c in cs if c.get("excluded")]
                if excluded:
                    gaps["excluded_alternatives"] += 1
                if k == "49524":
                    controls[k] = u
                for other in excluded:
                    alternatives.append(
                        [
                            area,
                            k,
                            u["leader"],
                            leader["pct"],
                            other["cokey"],
                            other["pct"],
                            other["excluded"],
                        ]
                    )
                if any(c["pct"] >= leader["pct"] for c in excluded):
                    gaps["at_least_as_large_as_leader"] += 1
                if any(c["excluded"] == "missing_boundary_k" for c in excluded):
                    gaps["missing_boundary_k"] += 1
                if any(c.get("completion") or c.get("substitute") for c in cs):
                    gaps["any_borrowing"] += 1
            for c in cs:
                material = c["material"]
                if "excluded" in c:
                    exclusions[c["excluded"]] += 1
                    first_excluded.setdefault(c["excluded"], [k, c["cokey"]])
                materials[material] += 1
                borrowed = c.get("completion") or c.get("substitute")
                method = borrowed["scope"] if borrowed else "none"
                if borrowed:
                    assert material in ("mineral", "no_horizons"), k
                if method in ("national_center", "survey_center"):
                    assert state == "review", k
                if c.get("estimates"):
                    assert material == "mineral"
                    estimates += sum(
                        bool(v["fc"] or v["wp"] or v["k"]) for v in c["estimates"]
                    )
                methods[method] += 1
                key = (area, state, material, method)
                if key not in groups:
                    groups[key] = [
                        0,
                        k,
                        c["cokey"],
                        c["pct"],
                        c["contact_cm"],
                        (borrowed or {}).get("cokey"),
                    ]
                groups[key][0] += 1
        parts.append(
            [name, len(seen) - start, manifest["parts"][name], receipt["sha256"]]
        )
    assert (
        len(seen) == manifest["counts"]["mapunit"] == 331762
        and sum(materials.values()) == 1204944
    )
    assert len(samples) == len(target)

    def table(file, head, rows):
        with (dest / file).open("w", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(head.split())
            w.writerows(rows)

    table("partitions.csv", "name units source_sha256 decisions_sha256", parts)
    table(
        "alternatives.csv",
        "survey mukey leader leader_pct excluded_cokey excluded_pct reason",
        alternatives,
    )
    table(
        "inventory.csv",
        "basin survey mukey status confirmed_pct total_pct leader depth_mm reasons",
        sorted(samples),
    )
    table(
        "groups.csv",
        "survey status material donor components example_mukey example_cokey share_pct contact_cm donor_cokey",
        [list(k) + v for k, v in sorted(groups.items())],
    )
    (dest / "cases.json").write_text(
        json.dumps(controls, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    result = dict(
        stamp,
        first=first,
        exclusions=exclusions,
        first_excluded=first_excluded,
        candidate_selection=gaps,
        donor_sha256=manifest["donor_sha256"],
        sole_issue=counts,
        units=units,
        materials=materials,
        methods=methods,
        issues=problems,
        rock_candidates=rocks,
        all_rock=empty,
        estimated_horizons=estimates,
        bytes=total_size,
        catalogs_sha256=sha_all.hexdigest(),
        groups=len(groups),
    )
    (dest / "national.json").write_text(json.dumps(result, indent=2) + "\n")
    print(result)


if __name__ == "__main__":
    summarize(*map(Path, sys.argv[1:]))
