"""Reuse unchanged S12 passes and route each changed set through the same channels."""

import csv
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from replay import MODES, digest, edit

base = Path(sys.argv[1]).resolve() / "P25/full/distributed"
out = Path(sys.argv[2]).resolve()
model = base.parent / "model"
assert digest(model) == (base / "model.sha256").read_text().strip()
with (base / "passes.csv").open() as f:
    prior = {int(r["hill"]): r["hbp_sha256"] for r in csv.DictReader(f)}
with (out / "passes.csv").open() as f:
    updates = {(int(r["hill"]), r["mode"]): r for r in csv.DictReader(f)}
assert len(updates) == 543 and len(prior) == 601


def route(mode):
    case = out / mode
    passes = case / "output"
    passes.mkdir()
    for h in range(1, 602):
        name = f"H{h}.hbp"
        soil = f"runs/p{h}.sol"
        ref = base / soil
        if (h, mode) in updates:
            row = updates[h, mode]
            assert (case / soil).read_text() == edit(ref.read_text(), mode)[0]
            assert digest(case / soil) == row["soil_sha256"]
            source = case / f"hills/{h}" / name
            expected = row["hbp_sha256"]
        else:
            assert digest(case / soil) == digest(ref)
            source = base / "output" / name
            expected = prior[h]
        assert digest(source) == expected
        shutil.copyfile(source, passes / name)
    with (case / "route.log").open("wb") as log:
        subprocess.run(
            [
                model,
                "watershed",
                "runs/width.toml",
                "out",
                "--threads",
                sys.argv[3],
                "--pass-memory-mib",
                "4096",
            ],
            cwd=case,
            stdout=log,
            stderr=log,
            check=True,
        )
    print(mode, "routed", flush=True)


with ThreadPoolExecutor(len(MODES)) as pool:
    list(pool.map(route, MODES))
