"""Check a real, connected 2.2 history against its published GW8 fingerprint."""

import csv
import json
import subprocess
import sys
from pathlib import Path

from bench_network import ROOT, fingerprint, sha


def main(deck, work):
    path = ROOT.parent / "20261228_groundwater/gw8/results/D2-samples.csv"
    with path.open() as f:
        ref = next(r for r in csv.DictReader(f) if r["case"] == "archive")
    assert sha(deck) == ref["deck_sha256"]
    pinned = json.loads((work / "results/builds.json").read_text())
    with (work / "results/legacy.csv").open("w") as file:
        writer = csv.writer(file, lineterminator="\n")
        writer.writerow(
            [
                "build",
                "binary_sha256",
                "deck_sha256",
                "output_bytes",
                "output_sha256",
                "stderr_sha256",
            ]
        )
        for name in ("base", "compact"):
            exe = work / name
            assert sha(exe) == pinned["hashes"][name]
            d = work / ("legacy-" + name)
            d.mkdir()
            with (d / "stderr").open("wb") as log:
                subprocess.run(
                    [
                        "taskset",
                        "-c",
                        "16-23",
                        exe,
                        "watershed",
                        deck,
                        d / "output",
                        "--threads",
                        "8",
                        "--pass-memory-mib",
                        "512",
                    ],
                    stderr=log,
                    check=True,
                )
            folder = d / "output"
            size = sum(p.stat().st_size for p in folder.rglob("*") if p.is_file())
            digest = fingerprint(folder)
            assert digest == ref["output_sha256"] and size == int(
                ref["output_bytes"]
            ), (name, digest, size)
            writer.writerow(
                [name, sha(exe), sha(deck), size, digest, sha(d / "stderr")]
            )
            print(name, digest, flush=True)
        assert sha(work / "legacy-base/stderr") == sha(work / "legacy-compact/stderr")


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    main(*map(Path, sys.argv[1:]))
