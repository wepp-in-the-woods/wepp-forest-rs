"""Route the frozen hill histories on the same corrected network at 19 Pa."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

base, reference, observer, work = (Path(p).resolve() for p in sys.argv[1:])
repo = Path(__file__).resolve().parents[3]
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
binary = repo / "target/release/wepp-forest-rs"
widths = pd.read_csv(
    Path(__file__).resolve().parents[1]
    / "20261214_blackwood_widths/blackwood_widths.csv"
)
slope = reference / "runs/pw0.slp"
assert list(widths.rebuilt_wepp_m) == [
    float(row.split()[1]) for row in slope.read_text().splitlines()[2::3]
]


def route(job):
    name, mode = job
    src = base / name
    assert len(list((src / "output").glob("H*.hbp"))) == 586
    dest = work / name / mode
    folder = dest / "runs"
    folder.mkdir(parents=True)
    (dest / "output").symlink_to(src / "output", target_is_directory=True)
    for p in (src / "runs").iterdir():
        (folder / p.name).symlink_to(slope if p.name == "pw0.slp" else p)
    for f in ("pw0.chn", "pw0.sol", "pw0.str"):
        assert (folder / f).read_bytes() == (reference / "runs" / f).read_bytes()
    if mode == "passes":
        with (work / name / "passes.csv").open("wb") as stream:
            subprocess.run(
                [binary, "pass-boundary", folder / "pw0.run", "--forest-sources"],
                env=env,
                stdout=stream,
                check=True,
            )
    else:
        with (dest / "log").open("wb") as stream:
            subprocess.run(
                [
                    observer if mode == "trace" else binary,
                    "watershed",
                    folder / "pw0.run",
                    dest / "routed",
                    "--threads",
                    "5",
                    "--forest-sources",
                ],
                env=env,
                stderr=stream,
                check=True,
            )
    print(name, mode, flush=True)


names = ("rock25", "k65", "k65M1")
jobs = [
    (name, mode)
    for mode in ("trace", "release", "passes")
    for name in names
    if mode != "trace" or name != "rock25"
]
with ThreadPoolExecutor(len(jobs)) as pool:
    list(pool.map(route, jobs))
for name in names:
    baseline = reference if name == "rock25" else work / name / "trace"
    for f in ("water_events.csv", "chan.out", "chanwb.out"):
        assert (work / name / "release/routed" / f).read_bytes() == (
            baseline / "routed" / f
        ).read_bytes()
