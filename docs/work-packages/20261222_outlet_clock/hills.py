"""Repeat the bounded hill clock experiment on the two corrected passes."""

import runpy
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
build = runpy.run_path(str(HERE.parent / "20261222_time_refinement/replay.py"))["build"]
PIN = "674b0e54b7708434e53f53895a8143543916c332"


def hill(site, root, divisor, binary, deck):
    original = site / ("control/1143" if deck == 1143 else "side/1143")
    path = root / "runs" / str(deck) / str(divisor)
    runs = shutil.copytree(original / "runs", path / "runs")
    with (path / "log").open("wb") as log:
        subprocess.run(
            [
                binary,
                "hillslopes",
                path / "reports",
                runs / "hill.toml",
                "--threads",
                "1",
            ],
            stderr=log,
            check=True,
        )
    print(deck, divisor, "complete", flush=True)


def series(site, root, divisor):
    binary = build(root, divisor, pin=PIN)
    with ThreadPoolExecutor(2) as pool:
        list(
            pool.map(lambda deck: hill(site, root, divisor, binary, deck), (1143, 925))
        )


if __name__ == "__main__":
    site, root = (Path(x).resolve() for x in sys.argv[1:])
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda d: series(site, root, d), (4, 2, 1)))
