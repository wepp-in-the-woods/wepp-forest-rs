"""Run both station-selected rules on all Blackwood hills and channels."""

import csv
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIT = HERE.parent / "calibration"
sys.path.insert(0, str(FIT))
from run import MODES, SPRING, configure


def stage(archive, root):
    with (FIT / "optima.csv").open() as f:
        selected = {row["rule"]: float(row["value_c"]) for row in csv.DictReader(f)}
    assert set(selected) == {"HP", "RST"}
    for rule, value in selected.items():
        case = root / rule
        (case / "full").mkdir(parents=True)
        shutil.copy2("target/release/wepp-forest-rs", case / "full/model")
        shutil.copytree(archive / "P25/base", case / "base")
        runs = case / "base/runs"
        for path in [runs / f"p{i}.run.toml" for i in range(1, 602)] + [
            runs / "width.toml"
        ]:
            path.write_bytes(configure(path.read_bytes(), rule, value))


def replay(case, mode, workers):
    with (case / f"{mode}.log").open("x") as log:
        subprocess.run(
            [
                "/usr/bin/time",
                "-v",
                sys.executable,
                "-B",
                SPRING / "replay.py",
                case / "base",
                case / "full",
                MODES[mode],
                "--workers",
                str(workers),
                "--threads",
                "12",
            ],
            check=True,
            stdout=log,
            stderr=log,
        )
    print("Completed", case, mode, flush=True)


if __name__ == "__main__":
    archive, root = (Path(x).resolve() for x in sys.argv[1:])
    stage(archive, root)
    with ThreadPoolExecutor(4) as pool:
        jobs = [
            pool.submit(replay, root / rule, mode, workers)
            for rule in ("RST", "HP")
            for mode, workers in [("D", 20), ("S", 4)]
        ]
        for job in jobs:
            job.result()
