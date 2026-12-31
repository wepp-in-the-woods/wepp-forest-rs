"""Independent raster-area, provenance, export and Forest reader checks."""

import csv
import hashlib
import json
import math
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pyarrow.parquet as pq


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(root, exe, basin, units, dest):
    job = read(root / f"{basin}.json")
    folder = root / basin
    index = pq.read_table(folder / "soils.parquet").to_pylist()
    rows = {(r["hillslope_id"], r["ofe"]): r for r in index}
    assert len(rows) == len(index)
    counts = Counter()
    areas = Counter()
    paths = []
    checks = root / "checks" / basin
    checks.mkdir(parents=True, exist_ok=True)
    totals = Counter()
    manifest = {}
    for hill, planes in job["hills"].items():
        base, record, file = [
            folder / f"p{hill}.{suffix}"
            for suffix in ("base.yaml", "base.evidence.json", "soil.yaml")
        ]
        digests = list(map(digest, (base, record, file)))
        manifest[hill] = digests
        receipt = read(record)
        assert (
            receipt["catalog"] == units["identity"]
            and receipt["policy"] == "rock-mineral-v2"
        )
        assert (
            receipt["raster_sha256"] == job["raster"]
            and receipt["base_sha256"] == digests[0]
        )
        keyset = set().union(*(p["weights_m2"] for p in planes))
        assert receipt["units"] == {k: units["records"][k] for k in keyset}
        assert receipt["source"] == {k: units["source"][k] for k in keyset}
        fractions = []
        for i, (plane, b, o, line) in enumerate(
            zip(
                planes,
                read(base)["ofes"],
                read(file)["ofes"],
                receipt["footprints"],
                strict=True,
            ),
            1,
        ):
            idx = rows.pop((int(hill), i))
            assert [idx[k + "_sha256"] for k in ("base", "evidence", "soil")] == digests
            assert (
                idx["mukey"] == b["source_key"] and idx["landuse"] == plane["effective"]
            )
            assert (
                idx["selected"] == plane["selected"]
                and idx["authority"] == plane["authority"]
            )
            assert {k: v for k, v in o.items() if k != "specialization"} == b
            areas.update(plane["weights_m2"])
            area = plane["area_m2"]
            assert area == sum(plane["weights_m2"].values()) == line["area_m2"]
            assert line["weights_m2"] == plane["weights_m2"]
            for label in ("bedrock", "rubble"):
                m = sum(
                    a * receipt["units"][k][label + "_pct"] / 100
                    for k, a in plane["weights_m2"].items()
                )
                assert math.isclose(m, line[label + "_m2"])
                totals[label] += m
            f = (line["bedrock_m2"] + 0.5 * line["rubble_m2"]) / area
            assert (
                math.isclose(f, b["rock_area_fraction"])
                and idx["rock_area_fraction"] == b["rock_area_fraction"]
            )
            assert math.isclose(1 - f, line["mineral_m2"] / area)
            fractions.append(f)
            counts["mixed"] += len(plane["weights_m2"]) > 1
            counts["positive"] += f > 0
            counts["full"] += f == 1
            counts["proxy_leader"] += (
                receipt["units"][idx["mukey"]]["substitute"] is not None
            )
            counts["specialized"] += "specialization" in o
            if idx["landuse"] == "998":
                assert o["specialization"]["lookup"] == "armored bare"
                counts["armored"] += 1
        checked = checks / file.name
        checked.unlink(missing_ok=True)
        checked.symlink_to(file.resolve())
        Path(str(checked) + ".areas").write_text("".join(f"{f}\n" for f in fractions))
        paths.append(checked)
        export = subprocess.run(
            [exe, "export-soil", file], capture_output=True, check=False
        )
        if any(fractions):
            assert (
                export.returncode != 0
                and b"7778 cannot represent exposed rock" in export.stderr
            )
            counts["export_blocked"] += 1
        elif b"common resolved bottom boundary" in export.stderr:
            assert (
                export.returncode
                and len(
                    {
                        json.dumps(p["mineral"]["bottom_boundary"])
                        for p in read(base)["ofes"]
                    }
                )
                > 1
            )
            counts["export_boundary"] += 1
        elif export.returncode == 0:
            assert export.stdout.startswith(b"7778")
            counts["exported"] += 1
        else:
            raise ValueError(file, export.stderr)
    assert not rows
    subprocess.run([root / "read", *paths], check=True)
    for k, a in sorted(areas.items()):
        r = units["records"][k]
        sub = r["substitute"] or {}
        dest.append(
            {
                "basin": basin,
                "mukey": k,
                "area_m2": a,
                "bedrock_pct": r["bedrock_pct"],
                "rubble_pct": r["rubble_pct"],
                "d0_pct": r["rock_pct"],
                "soil_cokey": r["leader"],
                "proxy_mukey": sub.get("mukey"),
                "confidence": r["confidence"],
                "flags": "|".join(r["reasons"]),
            }
        )
    return dict(
        hills=len(paths),
        ofes=len(index),
        m2=sum(areas.values()),
        **counts,
        **totals,
        source=job["hashes"],
        parquet=digest(folder / "soils.parquet"),
        ordered_soil_digests=hashlib.sha256(
            json.dumps(manifest, sort_keys=True).encode()
        ).hexdigest(),
    )


if __name__ == "__main__":
    root, exe, out = map(Path, sys.argv[1:])
    units = read(root / "units.json")
    records = []
    results = {b: audit(root, exe, b, units, records) for b in ["BL", "CE"]}
    assert len(records) == 48
    with (out / "mapunits.csv").open("w") as f:
        w = csv.DictWriter(f, records[0].keys(), lineterminator="\n")
        w.writeheader()
        w.writerows(records)
    results["survey"] = read(root / "survey.json")
    results["subset"] = digest(root / "units.json")
    (out / "region.json").write_text(
        json.dumps(results, sort_keys=True, indent=2) + "\n"
    )
