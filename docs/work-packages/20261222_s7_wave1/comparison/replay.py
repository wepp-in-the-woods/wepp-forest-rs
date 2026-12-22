"""Replay the S7 histories from day one with all three executable builds."""

import runpy
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "20261222_profile"))
import timing


def kamloops(root):
    # Use the same verified input and conversion as the connected check.
    stage = runpy.run_path(str(HERE.parents[1] / "20261222_kamloops/run.py"))["stage"]
    source = root / "kamloops"
    source.mkdir()
    stage(source)
    for role in ["fortran", "production", "candidate"]:
        folder = root / role / "45"
        runs = folder / "runs"
        runs.mkdir(parents=True)
        for pattern in ["p45.*", "*.txt", "chan.inp", "h45.toml"]:
            for f in (source / "runs").glob(pattern):
                shutil.copy(f, runs)
        if role == "fortran":
            (folder / "output").mkdir()
            cmd = [root / "native"]
        else:
            deck = runs / "h45.toml"
            if role == "production":
                deck.write_text(
                    deck.read_text().removeprefix("distributed_hydrology = true\n")
                )
            cmd = [
                root / role / "model",
                "hillslopes",
                folder / "out",
                deck,
                "--threads",
                "1",
            ]
        with (
            (runs / "p45.run").open() as inp,
            (folder / "stdout").open("w") as stdout,
            (folder / "log").open("w") as log,
        ):
            subprocess.run(
                cmd, cwd=runs, stdin=inp, stdout=stdout, stderr=log, check=True
            )
        if role == "fortran":
            assert (
                "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
                in (folder / "stdout").read_text()
            )
        else:
            assert (folder / "out/H45.hbp").exists()
            assert (
                "distributed=upwind target_m=2 " in (folder / "log").read_text()
            ) == (role == "candidate")
        print(role, 45, "complete", flush=True)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    for role in sys.argv[2:] or ["fortran", "production", "candidate", "kamloops"]:
        if role == "kamloops":
            kamloops(root)
            continue
        mode = {
            "fortran": "native",
            "production": "standard",
            "candidate": "distributed",
        }[role]
        for idx in (1143, 485, 925, 1, 1641, 459, 1617, 1660):
            dest = root / role / str(idx)
            result = timing.run(
                root if mode == "native" else root / role, dest, idx, mode, True
            )
            print(role, idx, result, flush=True)
            if not result[-1]:
                raise RuntimeError(f"Replay failed in {dest}")
