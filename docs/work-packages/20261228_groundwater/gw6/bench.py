"""Two D2 comparisons, each with one warmup and five alternating pairs."""

import csv
import hashlib
import subprocess
import sys
from pathlib import Path

root, gw0 = map(Path, sys.argv[1:])
root = root.resolve()
bench = root / "bench"
bench.mkdir()
with (bench / "samples.csv").open("w") as stream:
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(
        [
            "case",
            "model",
            "repeat",
            "binary_sha256",
            "deck_sha256",
            "wall_s",
            "user_s",
            "system_s",
            "peak_kib",
            "output_bytes",
        ]
    )
    for name, a, b in [
        ("archive", gw0 / "scale/runs/gw.toml", gw0 / "scale/runs/gw.toml"),
        ("paired", root / "runs/paired.toml", root / "runs/scale.toml"),
    ]:
        for i in range(1, 7):
            order = [("baseline", a), ("candidate", b)]
            for model, deck in order if i % 2 else reversed(order):
                binary = (root / model).resolve()
                d = bench / f"{name}-{model}-{i}"
                d.mkdir()
                with (d / "stderr").open("w") as err:
                    subprocess.run(
                        [
                            "/usr/bin/time",
                            "-f",
                            "%e,%U,%S,%M",
                            "-o",
                            d / "time",
                            "taskset",
                            "-c",
                            "16-23",
                            binary,
                            "watershed",
                            deck,
                            d / "output",
                            "--threads",
                            "8",
                            "--pass-memory-mib",
                            "512",
                        ],
                        stderr=err,
                        check=True,
                    )
                out.writerow(
                    [
                        name,
                        model,
                        i,
                        hashlib.sha256(binary.read_bytes()).hexdigest(),
                        hashlib.sha256(deck.read_bytes()).hexdigest(),
                        *(d / "time").read_text().strip().split(","),
                        sum(
                            p.stat().st_size
                            for p in (d / "output").rglob("*")
                            if p.is_file()
                        ),
                    ]
                )
                stream.flush()
