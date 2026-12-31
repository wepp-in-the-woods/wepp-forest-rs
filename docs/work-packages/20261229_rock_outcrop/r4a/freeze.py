"""Verify the upstream R4 archive before profiling. All writes go to fresh scratch."""

import csv
import gzip
import hashlib
import sys
from pathlib import Path

R4 = Path(__file__).resolve().parents[1] / "r4/results"
ARMS = ("A", "D0")


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def rows(name):
    with (gzip.open if name.endswith(".gz") else open)(R4 / name, "rt") as f:
        return list(csv.DictReader(f))


def check(path, expected):
    if sha(path) != expected:
        raise ValueError(path)


def staged(x):
    for line in (R4 / "inputs.sha256").read_text().splitlines():
        digest, path = line.split("  ")
        if path.startswith("gw8/full/Map/hills/") and not path.endswith(".sol"):
            for deck in ("A", "M"):
                check(x / "inputs" / deck / Path(path).name, digest)


def verify(x, gw, project):
    staged(x)
    for name in ("inputs", "router"):
        for line in (R4 / f"{name}.sha256").read_text().splitlines():
            digest, path = line.split("  ")
            if name == "inputs":
                key, rel = path.split("/", 1)
                check({"gw8": gw, "project": project}[key] / rel, digest)
            elif path in ("router", "experimental_hill"):
                check(
                    gw / "final/pair/wepp_forest_rs_261228"
                    if path == "router"
                    else x / "solver",
                    digest,
                )
            else:
                for a in ARMS:
                    check(x / "network" / a / "runs" / path, digest)
    cases = {(r["arm"], r["hill"]): r for r in rows("cases.csv")}
    for a in ARMS:
        out = x / "network" / a / "output"
        check(
            out / "H.recharge.json",
            next(r["file_sha"] for r in rows("receipts.csv") if r["arm"] == a),
        )
        hills = [r for r in rows("handoff.csv.gz") if r["arm"] == a]
        assert len(hills) == 864
        for r in hills:
            h = r["hill"]
            path = x / a / h
            case = cases[a, h]
            assert a == r["source"]
            check(path / "fractions", case["fraction_sha"])
            check(
                x / "inputs" / ("M" if a == "D0" else "A") / f"p{h}.sol",
                case["soil_sha"],
            )
            for field, key in [
                ("terminal", "terminal_sha"),
                ("water", "water_sha"),
                ("pass.hbp", "hbp"),
            ]:
                check(path / field, r[key])
            check(out / f"H{h}.hbp", r["hbp"])
        print(a, len(hills), "histories verified", flush=True)


if __name__ == "__main__":
    verify(*map(Path, sys.argv[1:]))
