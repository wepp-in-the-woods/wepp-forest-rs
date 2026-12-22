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
    run_single(root, source, 45)


def h2637(root):
    from convert_run import render

    ref = "b03b7b644b81e961e775778fec672f6aa5e6e8e7"
    fixture = (
        "docs/work-packages/20260503-wb05a-h2637-ofe19-hourly-qcap-resolution/"
        "artifacts/replays/with_wepp_ui/runs"
    )
    source = root / "h2637"
    runs = source / "runs"
    runs.mkdir(parents=True)
    contents = subprocess.check_output(
        ["git", "-C", "../wepp-forest", "archive", f"{ref}:{fixture}"]
    )
    subprocess.run(["tar", "-x", "-C", runs], input=contents, check=True)
    (runs / "h2637.toml").write_text(
        "distributed_hydrology = true\n" + render(runs / "p2637.run")
    )
    run_single(root, source, 2637)


def run_single(root, source, idx, roles=("fortran", "production", "candidate")):
    for role in roles:
        folder = root / role / str(idx)
        runs = folder / "runs"
        runs.mkdir(parents=True)
        for pattern in [f"p{idx}.*", "*.txt", "chan.inp", f"h{idx}.toml"]:
            for f in (source / "runs").glob(pattern):
                if f.suffix != ".err":
                    shutil.copy(f, runs)
        if role == "fortran":
            (folder / "output").mkdir()
            cmd = [root / "native"]
        else:
            deck = runs / f"h{idx}.toml"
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
            (runs / f"p{idx}.run").open() as inp,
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
            assert (folder / f"out/H{idx}.hbp").exists()
            assert (
                "distributed=upwind target_m=2 " in (folder / "log").read_text()
            ) == (role == "candidate")
        print(role, idx, "complete", flush=True)


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    for role in sys.argv[2:] or [
        "fortran",
        "production",
        "candidate",
        "kamloops",
        "h2637",
    ]:
        if role == "h2637":
            h2637(root)
            continue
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
