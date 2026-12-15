"""Run the P296 comparison, optionally checking all 864 original Cedar hills."""

import argparse
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from compare import CASES, HERE, hills, network
from passes import extract
from run import ENV, HILLS, stage
from run import hills as rust_hills

sys.path.insert(0, str(HERE.parent / "20261214_cedar_calibration/frost"))
from enable import enable


def fortran(binary, root, i):
    with (
        (root / "runs" / f"p{i}.run").open("rb") as deck,
        (root / f"p{i}.log").open("wb") as out,
    ):
        subprocess.run(
            [binary],
            cwd=root / "runs",
            env=ENV,
            stdin=deck,
            stdout=out,
            stderr=subprocess.STDOUT,
            check=True,
        )
    assert b"HILLSLOPE SIMULATION SUCCESSFULLY" in (root / f"p{i}.log").read_bytes()
    assert (root / "output" / f"H{i}.hbp").stat().st_size


def replay(args):
    work = args.workspace.resolve()
    work.mkdir()
    original = args.snapshot.resolve()
    frost = work / "source"
    enable(original, frost)
    for name in CASES:
        settings = (0.12, 0.0, 1.1, 0.25) if name.endswith("base0.12") else (0.04, 0.0)
        src = frost if name.startswith("frost_") else original
        root = work / "joined" / name
        stage(src, root, 1, settings[0], settings[1], *settings[2:])
        if args.network and name in CASES[:2]:
            with ThreadPoolExecutor(args.jobs) as pool:
                list(
                    pool.map(
                        lambda i, root=root: fortran(args.native.resolve(), root, i),
                        HILLS,
                    )
                )
            (work / "network").mkdir(exist_ok=True)
            (work / "network" / name).symlink_to(root, target_is_directory=True)
            candidate = work / "rust" / name
            (candidate / "output").mkdir(parents=True)
            # The output directory must be distinct even though inputs match.
            shutil.copytree(root / "runs", candidate / "runs")
            rust_hills(candidate, args.jobs)
            extract(root)
            extract(candidate)
        else:
            fortran(args.native.resolve(), root, 296)
    hills(work, args.parent.resolve())
    if args.network:
        network(work)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("snapshot", "workspace", "native", "parent"):
        p.add_argument(key, type=Path)
    p.add_argument("--network", action="store_true")
    p.add_argument("--jobs", type=int, default=16)
    replay(p.parse_args())
