"""Manual Kamloops replay from the original WEPPcloud inputs."""

import csv
import hashlib
import shutil
import subprocess
import sys
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARCHIVE = HERE.parent / "20261212_watershed_validation"
sys.path[:0] = [str(ARCHIVE), str(HERE.parents[2] / "tools")]
from convert_run import render
from replay import binary_control, manifest

NAME = "edde-ca-20261014"
SOURCE = Path("/wc1/runs/ed") / NAME / "wepp/runs"
BIN = Path("target/release/wepp-forest-rs").resolve()
HILLS = range(1, 54)


def stage(work):
    with (ARCHIVE / "networks.csv").open() as stream:
        old = next(r for r in csv.DictReader(stream) if r["project"] == NAME)
    path = shutil.copytree(
        SOURCE, work / "runs", ignore=shutil.ignore_patterns("*.err")
    )
    hills = manifest(
        path,
        [f"p{i}.{ext}" for i in HILLS for ext in ["run", "slp", "man", "cli", "sol"]],
    )
    assert hashlib.sha256(hills.encode()).hexdigest() == old["hill_manifest_sha256"]
    other = manifest(
        path,
        sorted(
            p.name
            for p in path.iterdir()
            if p.name.startswith("pw0.") or p.suffix in (".inp", ".txt")
        ),
    )
    assert hills + other == (HERE / "inputs.sha256").read_text()
    (work / "inputs.sha256").write_text(hills + other)
    assert (path / "pw0.imp").read_text().split()[1] == "0"
    assert binary_control(path / "pw0.run") == 53
    ws = (
        render(path / "pw0.run", reports=True)
        + "\n[routing]\ntrace_hillslope_sediment = true\n"
    )
    assert tomllib.loads(ws)["years"] == 1
    (path / "ws.toml").write_text(ws)
    for i in HILLS:
        text = "distributed_hydrology = true\n" + render(path / f"p{i}.run")
        c = tomllib.loads(text)
        assert (
            c["water_balance"] == "hourly"
            and c["years"] == 1
            and "irrigation" not in c["inputs"]
        )
        assert c["outputs"]["pass"] == f"H{i}.hbp"
        (path / f"h{i}.toml").write_text(text)


def run(work, n, standard=False):
    runs = work / "runs"
    case = "standard" if standard else str(n)
    dest = work / case
    dest.mkdir()
    output = dest / "output"
    # Keep all science and filenames in TOML. Both generations read the same inputs.
    prefix = "h"
    if standard:
        prefix = "std"
        for i in HILLS:
            (runs / f"std{i}.toml").write_text(
                (runs / f"h{i}.toml")
                .read_text()
                .removeprefix("distributed_hydrology = true\n")
            )
    ws = runs / f"ws{case}.toml"
    ws.write_text(
        (runs / "ws.toml").read_text().replace("../output/", f"../{case}/output/")
    )
    with (dest / "hill.log").open("wb") as log:
        subprocess.run(
            [
                BIN,
                "hillslopes",
                output,
                *(runs / f"{prefix}{i}.toml" for i in HILLS),
                "--threads",
                str(n),
            ],
            stderr=log,
            check=True,
        )
    print(case, "hillslopes", flush=True)
    with (dest / "boundary.csv").open("wb") as f:
        subprocess.run([BIN, "pass-boundary", ws], stdout=f, check=True)
    with (dest / "watershed.log").open("wb") as log:
        subprocess.run(
            [BIN, "watershed", ws, output, "--threads", str(n)], stderr=log, check=True
        )
    subprocess.run([BIN, "totalwatsed3", output], check=True)
    print(case, "complete", flush=True)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    stage(work)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda n: run(work, n), (8, 1)))

    run(work, 8, standard=True)
