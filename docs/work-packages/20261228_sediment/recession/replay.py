"""Manual daily source-ledger repeats. Only the scratch writer differs."""

import hashlib
import json
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
STORAGE = HERE.parent / "storage/results"
WATER = ["local0", "L50T10", "L50T30", "spring50"]
CASES = [*WATER, "K2settle", "K2power4"]


def original(z, r, name):
    return (z if name == "local0" else r) / name


def digest(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def run(z, r, y):
    rec = json.loads((z / "output/H.recharge.json").read_text())
    assert (
        rec["receipt"]["sha256"]
        == json.loads((HERE.parent / "outlet/results/generation.json").read_text())[
            "receipt"
        ]
    )
    (y / "output").symlink_to(z / "output", target_is_directory=True)

    def route(name):
        path = y / name
        shutil.copytree(original(z, r, name) / "runs", path / "runs")
        with (path / "route.log").open("w") as log:
            subprocess.run(
                [
                    "/usr/bin/time",
                    "-f",
                    "cost %e %U %S %M",
                    y / "code/target/release/wepp-forest-rs",
                    "watershed",
                    "runs/width.toml",
                    "out",
                    "--threads",
                    "7",
                    "--pass-memory-mib",
                    "4096",
                ],
                cwd=path,
                stdout=log,
                stderr=log,
                check=True,
            )
        print(name, flush=True)

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(route, CASES))


if __name__ == "__main__":
    run(*(Path(p).resolve() for p in sys.argv[1:]))
