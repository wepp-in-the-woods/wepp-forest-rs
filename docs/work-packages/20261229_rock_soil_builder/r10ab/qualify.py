"""Manual national replay in the isolated WEPPpy development image."""

import argparse
import json
import multiprocessing
import subprocess
import tempfile
from pathlib import Path

import forest_soils
import pyarrow.parquet as pq
from wepppy.soils.forest_rs import coverage, evidence, project

LOOKUP = Path("wepppy/nodb/mods/disturbed/data/disturbed_land_soil_lookup.csv")


def plane(area, weights):
    return {
        "selected": "42",
        "effective": "42",
        "authority": "landcover",
        "area_m2": area,
        "weights_m2": weights,
    }


def verify(units, hills, root, identity):
    coverage.build(root, hills, units, LOOKUP, identity, saturation=0.75, frost=True)
    table = pq.read_table(root / "soils.parquet", use_threads=False).to_pylist()
    files = []
    hashes = {}
    offset = 0
    for hill, planes in hills.items():
        base = root / f"p{hill}.base.yaml"
        path = root / f"p{hill}.soil.yaml"
        files.append(path)
        expected = {
            "base_sha256": project.digest(base),
            "soil_sha256": project.digest(path),
            "evidence_sha256": project.digest(base.with_suffix(".evidence.json")),
        }
        rows = table[offset : offset + len(planes)]
        offset += len(planes)
        assert len(rows) == len(planes)
        for i, row in enumerate(rows, 1):
            assert expected.items() <= row.items()
            assert (row["hillslope_id"], row["ofe"]) == (hill, i)
        Path(str(path) + ".areas").write_text(
            "".join(str(r["rock_area_fraction"]) + "\n" for r in rows)
        )
        hashes[hill] = expected
    assert len(table) == offset
    subprocess.run([args.reader, *files], check=True)
    return evidence.digest([hashes, table])


def partition(name):
    units = catalog.resolve(name)
    keys = sorted(units.source, key=int)
    assert len(keys) == len(units.records) - 1
    # Group independent one-key checks in the same parser call to reduce I/O.
    hills = {
        j + 1: [plane(1.0, {k: 1.0}) for k in keys[j : j + 16]]
        for j in range(0, len(keys), 16)
    }
    with tempfile.TemporaryDirectory(dir=args.out) as work:
        checksum = verify(units, hills, Path(work) / "hills", catalog.parts[name])
    with (args.out / name).open("w") as out:
        for k in keys:
            r = units.records[k]
            assert r["mukey"] == k
            assert (
                abs(
                    sum(c["effective_pct"] for c in r["components"])
                    + r["unidentified_pct"]
                    - 100
                )
                < 1e-9
            )
            assert abs(r["bedrock_pct"] + r["rubble_pct"] / 2 - r["rock_pct"]) < 1e-9
            row = {
                k: r[k]
                for k in (
                    "mukey",
                    "areasymbol",
                    "leader",
                    "bedrock_pct",
                    "rubble_pct",
                    "rock_pct",
                    "reasons",
                    "substitute",
                    "unidentified_pct",
                )
            }
            row["depth_mm"] = (
                r["mineral"]["layers"][-1]["bottom_mm"] if r["mineral"] else 0
            )
            row["k_mm_h"] = (
                r["mineral"]["bottom_boundary"]["conductivity_mm_h"]
                if r["mineral"]
                else None
            )
            out.write(evidence.encoded(row).decode() + "\n")
    return name, checksum


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("survey", type=Path)
    parser.add_argument("reader", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--reverse", action="store_true")
    parser.add_argument("--jobs", type=int, default=10)
    parser.add_argument("--spatial", type=Path)
    args = parser.parse_args()
    args.out.mkdir()
    catalog = coverage.catalog(args.survey, forest_soils, reverse=args.reverse)
    print("frozen", catalog.identity, flush=True)
    names = sorted(catalog.parts, reverse=args.reverse)
    checks = {}
    with multiprocessing.get_context("fork").Pool(args.jobs) as workers:
        for name, checksum in workers.imap_unordered(partition, names):
            checks[name] = checksum
            if len(checks) % 20 == 0:
                print("passed", len(checks), flush=True)
    if args.spatial:
        cases = json.loads(args.spatial.read_bytes())
        selected = None
        needed = {k for c in cases for k in c["weights"]}
        for name in names:
            keys = {
                json.loads(line)["mukey"]
                for line in (args.out / name).read_text().splitlines()
            } & needed
            if keys:
                batch = catalog.resolve(name)
                few = coverage.Units(
                    catalog.identity,
                    {k: batch.records[k] for k in keys | {coverage.GAP}},
                    {k: batch.source[k] for k in keys},
                )
                if selected is None:
                    selected = few
                else:
                    selected.merge(few)
        checks["spatial"] = verify(
            selected,
            {i: [plane(c["area"], c["weights"])] for i, c in enumerate(cases, 1)},
            args.out / "spatial",
            project.digest(args.spatial),
        )
    evidence.publish(args.out / "checks.json", checks)
    print("passed", evidence.digest(checks))
