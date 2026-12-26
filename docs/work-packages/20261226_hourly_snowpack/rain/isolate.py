"""Switch only the interior transfer calculation, keeping the N5 S-legacy inputs."""

import csv
import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

archive, work = [Path(p).resolve() for p in sys.argv[1:3]]
control = archive / "cedar/S-legacy"
variant = work / "former-limit"
exe = work / "pre/target/release/wepp-forest-rs"


def run(i):
    out = variant / "hills" / str(i)
    name = f"H{i}.hbp"
    path = variant / "output" / name
    if not path.exists():
        with (variant / f"{i}.log").open("w") as log:
            subprocess.run(
                [exe, "hillslopes", out, f"runs/p{i}.run.toml", "--threads", "1"],
                cwd=variant,
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        path.hardlink_to(out / name)


if __name__ == "__main__":
    if not (variant / "runs").exists():
        shutil.copytree(control / "runs", variant / "runs")
    (variant / "output").mkdir(exist_ok=True)
    h = hashlib.sha256()
    for p in sorted((variant / "runs").iterdir()):
        h.update(p.name.encode() + b"\0" + hashlib.sha256(p.read_bytes()).digest())
    with (Path(__file__).resolve().parents[1] / "n5/inputs.csv").open() as f:
        assert h.hexdigest() == next(
            r["sha256"]
            for r in csv.DictReader(f)
            if (r["basin"], r["mode"], r["case"]) == ("cedar", "S", "legacy")
        )
    with (control / "audit.csv").open() as f:
        hills = sorted(csv.DictReader(f), key=lambda row: -float(row["cpu_s"]))
    with ThreadPoolExecutor(int(sys.argv[3])) as pool:
        for j, _ in enumerate(pool.map(run, [row["hill"] for row in hills]), 1):
            if j % 100 == 0 or j == 864:
                print(j, flush=True)
    with (variant / "watershed.log").open("w") as log:
        subprocess.run(
            [
                exe,
                "watershed",
                "runs/pw0.run.toml",
                "out",
                "--threads",
                "10",
                "--pass-memory-mib",
                "4096",
            ],
            cwd=variant,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
