"""Replay Forest and verify the additional observations leave all reports intact."""

import shutil
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from probe import CASES, DATES

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "20261214_topanga_mutations")
)
from replay import forest, sha


def run(hill):
    root = work / "forest" / hill.parent.name / hill.name
    control = root / "baseline/request.bin"
    for case in CASES + ["fixed-cover-minus", "fixed-cover-plus"]:
        src = hill / case.removeprefix("fixed-")
        dest = root / case
        runs = dest / "runs"
        shutil.copytree(src / "runs", runs, ignore=shutil.ignore_patterns("census.csv"))
        (dest / "output").mkdir()
        if case.startswith("fixed-"):
            shutil.copyfile(control, runs / "control.bin")
        files = forest(
            work / "native/src/wepp_hill", dest, runs / f"p{hill.name[1:]}.run"
        )
        if case.startswith("fixed-"):
            assert (runs / "request.bin").read_bytes() == control.read_bytes()
            shutil.move(
                dest / f"output/H{hill.name[1:]}.ebe.dat", dest / "delivery.dat"
            )
        else:
            assert files == {
                p.name: sha(p.read_bytes()) for p in (src / "output").iterdir()
            }
            assert (runs / "census.csv").read_bytes() == (
                src / "runs/census.csv"
            ).read_bytes()
        assert (runs / "hour.bin").stat().st_size == len(DATES) * 36 * 4
        for filename in ["hour.bin", "request.bin", "census.csv"]:
            shutil.move(runs / filename, dest / filename)
        shutil.rmtree(runs)
        shutil.rmtree(dest / "output")


if __name__ == "__main__":
    work, census = map(Path, sys.argv[1:3])
    hills = sorted(p.parent for p in (census / "cases").glob("*/*/cover-plus"))
    assert len(hills) == 264
    with ThreadPoolExecutor(int(sys.argv[3])) as pool:
        for i, _ in enumerate(pool.map(run, hills), 1):
            if i % 20 == 0:
                print(i, flush=True)
