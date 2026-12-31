"""Manual Cedar R4d benchmark. Use a private pass directory and run serially."""

import csv
import gzip
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "r4c"))
from routes import contrast, fingerprint, sha, watch

R4 = ROOT / "r4/results"
CASES = [
    ("D0", "base"),
    ("D0", "compact"),
    ("A", "frozen"),
    ("A", "base"),
    ("A", "compact"),
]
CPUS = "16-25"


def read(name):
    with (gzip.open if name.endswith(".gz") else open)(R4 / name, "rt") as f:
        return list(csv.DictReader(f))


def prepare(x, w):
    manifest = {
        name: value
        for value, name in (
            line.split() for line in (R4 / "router.sha256").read_text().splitlines()
        )
    }
    prior = {r["arm"]: r for r in read("network_cost.csv") if r["trial"] == "main"}
    receipts = {r["arm"]: r["file_sha"] for r in read("receipts.csv")}
    hashes = {name: sha(w / name) for name in ("frozen", "base", "compact")}
    assert hashes["frozen"] == manifest["router"]
    assert sha(x / "solver") == manifest["experimental_hill"]
    result = {"hashes": hashes, "inputs": {}}
    passes = read("handoff.csv.gz")
    for arm in ["A", "D0", "D1"]:
        folder = x / "network" / arm
        for name, expected in manifest.items():
            if name not in ("router", "experimental_hill"):
                assert sha(folder / "runs" / name) == expected, (arm, name)
        assert sha(folder / "output/H.recharge.json") == receipts[arm]
        files = [r for r in passes if r["arm"] == arm]
        assert sorted(int(r["hill"]) for r in files) == list(range(1, 865))
        size = 0
        for r in files:
            p = folder / "output" / ("H" + r["hill"] + ".hbp")
            assert p.stat().st_size == int(r["bytes"]) and sha(p) == r["hbp"], p
            size += int(r["bytes"])
        assert fingerprint(folder / "main/output") == prior[arm]["output_sha"]
        result["inputs"][arm] = {
            "pass_bytes": size,
            "receipt": receipts[arm],
            "archive_sha": prior[arm]["output_sha"],
            "stderr_sha": sha(folder / "main/stderr"),
        }
        print(arm, "verified", size, flush=True)
    (w / "results/builds.json").write_text(json.dumps(result, indent=2) + "\n")


def sequence():
    for arm, build in [("D1", "base"), ("D1", "compact")]:
        yield -1, arm, build
    for block in range(6):
        for arm, build in CASES if block % 2 else reversed(CASES):
            yield block, arm, build


def run(x, w):
    pinned = json.loads((w / "results/builds.json").read_text())
    for name, expected in pinned["hashes"].items():
        assert sha(w / name) == expected
    seen = {}
    results = []
    for index, (block, arm, build) in enumerate(sequence()):
        src = x / "network" / arm
        expected = pinned["inputs"][arm]
        tag = f"route-{block}-{arm}-{build}"
        dest = w / tag
        stamp = dest / "verified.json"
        if not stamp.exists():
            # Preload the same generation before every command, including warm-ups.
            for h in range(1, 865):
                (src / "output" / f"H{h}.hbp").read_bytes()
            dest.mkdir()
            print(time.ctime(), tag, "start", flush=True)
            cmd = [
                "/usr/bin/time",
                "-f",
                "%e,%U,%S,%M",
                "-o",
                dest / "usage",
                "taskset",
                "-c",
                CPUS,
                w / build,
                "watershed",
                src / "runs/pw0.run.toml",
                dest / "output",
                "--threads",
                "10",
                "--pass-memory-mib",
                "4096",
            ]
            with (dest / "stderr").open("xb") as log:
                opens = watch(src / "output", cmd, log)
            assert len(opens) == 864 and set(opens.values()) == {24}, opens.most_common(
                3
            )
            wall, user, system, rss = (dest / "usage").read_text().strip().split(",")
            diag = sha(dest / "stderr")
            assert diag == expected["stderr_sha"], (tag, diag)
            digest = fingerprint(dest / "output")
            if (arm, build) not in seen:
                contrast(
                    src / "main/output",
                    dest / "output",
                    pinned["hashes"]["frozen"],
                    pinned["hashes"][build],
                )
            else:
                assert digest == seen[arm, build], tag
            if build == "frozen":
                assert digest == expected["archive_sha"]
            size = sum(
                p.stat().st_size for p in (dest / "output").rglob("*") if p.is_file()
            )
            row = {
                "index": index,
                "block": block,
                "arm": arm,
                "build": build,
                "wall_s": wall,
                "user_s": user,
                "system_s": system,
                "rss_kib": rss,
                "pass_bytes": expected["pass_bytes"],
                "opens": opens.total(),
                "output_bytes": size,
                "output_sha": digest,
                "stderr_sha": diag,
            }
            stamp.write_text(json.dumps(row) + "\n")
        row = json.loads(stamp.read_text())
        assert (row["index"], row["arm"], row["build"], row["block"]) == (
            index,
            arm,
            build,
            block,
        )
        assert row["output_sha"] == seen.setdefault((arm, build), row["output_sha"])
        results.append(row)
        print(time.ctime(), tag, row["wall_s"], row["rss_kib"], flush=True)
        with (w / "results/routes.csv").open("w") as f:
            writer = csv.DictWriter(f, list(row), lineterminator="\n")
            writer.writeheader()
            writer.writerows(results)


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    {"prepare": prepare, "run": run}[sys.argv[1]](*map(Path, sys.argv[2:]))
