"""Build one-variable changes to the archived Blackwood routing inputs."""

import csv
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

src, work, forest = (Path(s).resolve() for s in sys.argv[1:4])
repo = Path(__file__).resolve().parents[3]
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
passes = list((src / "output").glob("H*.hbp"))
assert len(passes) == 586
with (work / "blackwood_widths.csv").open() as f:
    widths = list(csv.DictReader(f))
assert [int(row["wepp_id"]) for row in widths] == list(range(587, 893))


def mutate(path, pa):
    lines = path.read_bytes().splitlines(keepends=True)
    if path.suffix == ".slp":
        for i, row in enumerate(widths):
            j = 2 + i * 3
            token = list(re.finditer(rb"\S+", lines[j]))[1]
            assert float(token[0]) == float(row["archived_wepp_m"])
            value = row["rebuilt_wepp_m"].encode()
            lines[j] = lines[j][: token.start()] + value + lines[j][token.end() :]
    elif pa != 19:
        start, step, field = (12, 10, 2) if path.suffix == ".chn" else (3, 3, 7)
        indices = [i for i in range(start, len(lines), step) if lines[i].strip()]
        assert len(indices) == 306
        for i in indices:
            tokens = list(re.finditer(rb"\S+", lines[i]))
            token = tokens[field]
            assert float(token[0]) == 19 and float(tokens[field - 1][0]) == 1e-6
            lines[i] = (
                lines[i][: token.start()] + str(pa).encode() + lines[i][token.end() :]
            )
    return b"".join(lines)


def run(job):
    model, pa = job
    dest = work / model / f"t{pa}"
    folder = dest / "runs"
    folder.mkdir(parents=True)
    (dest / "output").mkdir()
    for path in passes:
        (dest / "output" / path.name).symlink_to(path)
    for path in (src / "runs").iterdir():
        target = folder / path.name
        if path.name in ("pw0.slp", "pw0.sol", "pw0.chn"):
            target.write_bytes(mutate(path, pa))
        else:
            target.symlink_to(path)
    deck = folder / "pw0.run"
    with (dest / "log").open("wb") as log:
        if model == "forest":
            with deck.open("rb") as f:
                subprocess.run(
                    [forest],
                    cwd=folder,
                    stdin=f,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                    env=env,
                )
            assert (
                b"WEPP COMPLETED WATERSHED SIMULATION SUCCESSFULLY"
                in (dest / "log").read_bytes()
            )
        else:
            binary = (
                work / "observer" if model == "trace" else repo
            ) / "target/release/wepp-forest-rs"
            subprocess.run(
                [
                    binary,
                    "watershed",
                    deck,
                    dest / "routed",
                    "--threads",
                    "5",
                    "--forest-sources",
                ],
                stderr=log,
                check=True,
                env=env,
            )
    print(model, pa, "complete", flush=True)


jobs = [(model, pa) for model in ("forest", "trace", "rust") for pa in (19, 10)] + [
    ("rust", pa) for pa in (15, 25, 35, 50)
]
with ThreadPoolExecutor(len(jobs)) as pool:
    list(pool.map(run, jobs))
