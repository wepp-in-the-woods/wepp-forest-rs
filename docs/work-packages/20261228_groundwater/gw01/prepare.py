"""Freeze GW0 inputs and copy complete annual HBP blocks for the GW1 pilot."""

import csv
import hashlib
import sys
import tomllib
from pathlib import Path

HERE = Path(__file__).resolve().parent
WP = HERE.parents[1]
D7 = WP / "20261227_subsurface_hydrology"
SED = WP / "20261228_sediment"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def roots(a, b):
    return {
        "D10": a / "base/blackwood/D-both",
        "D25": a / "D25/blackwood/D-both",
        "Rule": b / "blackwood",
        "Map": b / "map",
    }


def deck(key):
    return "pw0.run.toml" if key == "Map" else "width.toml"


def passes(key):
    if key in ("D10", "D25"):
        with (D7 / "d7a/passes.csv").open() as f:
            return {
                int(r["hill"]): r["pass_sha256"]
                for r in csv.DictReader(f)
                if r["model"] == key
            }
    name, col = (
        ("blackwood", "rule_pass") if key == "Rule" else ("cedar", "control_pass")
    )
    with (D7 / "d7b" / name / "hills.csv").open() as f:
        return {int(r["hill"]): r[col] for r in csv.DictReader(f)}


def main(a, b, x):
    sys.path.insert(0, str(SED / "calibration"))
    from prefix import prefix

    with (x / "inputs.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            [
                "case",
                "deck",
                "years",
                "hills",
                "reaches",
                "structure_sha256",
                "deck_sha256",
                "inputs_sha256",
                "passes_sha256",
            ]
        )
        for key, case in roots(a, b).items():
            path = case / "runs" / deck(key)
            config = tomllib.loads(path.read_text())
            inputs = config["inputs"]
            checks = passes(key)
            hills = inputs["hillslopes_block"]
            n = len(hills)
            structure = path.parent / inputs["structure"]
            rows = [
                list(map(int, l.split()))
                for l in structure.read_text().splitlines()[1:]
                if l.strip()
            ]
            assert sorted(h for row in rows for h in row[1:4] if h) == list(
                range(1, n + 1)
            )
            assert len(checks) == n
            aggregate = hashlib.sha256()
            manifest = hashlib.sha256()

            def record(name, digest, aggregate=aggregate):
                aggregate.update(name.encode() + b"\0" + bytes.fromhex(digest))

            for name in sorted(v for v in inputs.values() if isinstance(v, str)):
                record(name, sha(path.parent / name))
            pilot = key in ("D10", "Rule")
            dest = x / (key + "-passes")
            if pilot:
                dest.mkdir()
            for h in hills:
                i = h["hillslope_id"]
                name = h["pass_file"]
                raw = (path.parent / name).read_bytes()
                digest = hashlib.sha256(raw).hexdigest()
                assert digest == checks[i] and raw.startswith(b"WFPHBP01\x02\0\x02\0")
                record(name, digest)
                manifest.update(f"{i} {digest}\n".encode())
                if pilot:
                    (dest / f"H{i}.hbp").write_bytes(prefix(raw, i))
            out.writerow(
                [
                    key,
                    path.name,
                    config["years"],
                    n,
                    len(rows),
                    sha(structure),
                    sha(path),
                    aggregate.hexdigest(),
                    manifest.hexdigest(),
                ]
            )
            print(key, n, len(rows), flush=True)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
