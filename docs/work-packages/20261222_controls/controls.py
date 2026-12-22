"""Reproduce the eight isolated H1 histories with and without observations."""

import runpy
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TIME = Path(__file__).resolve().parent.parent / "20261222_time_refinement"
PIN = "674b0e54b7708434e53f53895a8143543916c332"
DECKS = (1143, 485, 459, 1641, 1, 925, 1617, 1660)


def series(prior, root, name, binary):
    def run(deck):
        dest = root / name / str(deck)
        runs = shutil.copytree(prior / str(deck) / "runs", dest / "runs")
        file = runs / "hill.toml"
        if deck in (1617, 1660):
            old = prior / str(deck) / "budget.csv"
            assert str(old) in file.read_text()
            file.write_text(
                file.read_text().replace(str(old), str(dest / "budget.csv"))
            )
        with (dest / "log").open("wb") as log:
            subprocess.run(
                [binary, "hillslopes", "out", file, "--threads", "1"],
                cwd=dest,
                stderr=log,
                check=True,
            )
        print(name, deck, flush=True)

    with ThreadPoolExecutor(len(DECKS)) as pool:
        list(pool.map(run, DECKS))


if __name__ == "__main__":
    prior, root, release = (Path(x).resolve() for x in sys.argv[1:])
    build = runpy.run_path(str(TIME / "replay.py"))["build"]
    with ThreadPoolExecutor(2) as pool:
        clean = pool.submit(series, prior, root, "clean", release)
        probe = build(root, 1, pin=PIN)
        clean.result()
    series(prior, root, "probe", probe)
