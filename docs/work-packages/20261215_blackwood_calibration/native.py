"""Feed the same three daily decks and identical passes to native Forest."""

import os
import shutil
import subprocess
import sys
from pathlib import Path

work, binary = (Path(s).resolve() for s in sys.argv[1:])
trials = ["k1_s19", *(work / "daily_selection.txt").read_text().splitlines()]


def run(trial):
    src = work / "daily" / trial
    dest = work / "native" / trial
    out = dest / "output"
    out.mkdir(parents=True)
    # Use private output and copy all input files that Forest may rewrite.
    shutil.copytree(src / "runs", dest / "runs")
    for hbp in (src / "output").glob("H*.hbp"):
        (out / hbp.name).symlink_to(hbp)
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
    with (dest / "runs/pw0.run").open("rb") as deck, (dest / "log").open("wb") as log:
        subprocess.run(
            [binary],
            cwd=dest / "runs",
            stdin=deck,
            stdout=log,
            stderr=subprocess.STDOUT,
            env=env,
            check=True,
        )
    assert b"COMPLETED WATERSHED SIMULATION SUCCESSFULLY" in (dest / "log").read_bytes()
    print(trial, flush=True)


for trial in trials:
    run(trial)
