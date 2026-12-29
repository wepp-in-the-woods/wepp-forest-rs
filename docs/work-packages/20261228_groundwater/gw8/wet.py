"""Time one long, wet hillslope and verify the exact pass against its own generation."""

import csv
import subprocess
import sys
from pathlib import Path

from bench import BASE, sha


def measure(before, after, baseline, candidate, out):
    assert sha(baseline) == BASE
    out.mkdir()
    cases = [
        ("legacy", baseline, before / "runs", before / "output"),
        ("recharge", candidate, after / "hills", after / "output"),
    ]
    with (out / "wet.csv").open("x") as samples:
        writer = csv.writer(samples, lineterminator="\n")
        writer.writerow(
            "path repeat wall_s user_s system_s peak_kib bytes sha256 binary_sha256".split()
        )
        for i in range(4):
            for name, binary, decks, reference in (
                cases if i % 2 == 0 else reversed(cases)
            ):
                path = out / f"{name}-{i}.hbp"
                elapsed = path.with_suffix(".time")
                with path.open("xb") as data, path.with_suffix(".log").open("x") as log:
                    subprocess.run(
                        [
                            "/usr/bin/time",
                            "-f",
                            "%e,%U,%S,%M",
                            "-o",
                            elapsed,
                            "taskset",
                            "-c",
                            "16",
                            binary,
                            "write-pass",
                            decks / "p581.run.toml",
                        ],
                        stdout=data,
                        stderr=log,
                        check=True,
                    )
                digest = sha(path)
                assert digest == sha(reference / "H581.hbp"), path
                writer.writerow(
                    [
                        name,
                        i,
                        *elapsed.read_text().strip().split(","),
                        path.stat().st_size,
                        digest,
                        sha(binary),
                    ]
                )
                samples.flush()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    measure(*map(Path, sys.argv[1:]))
