"""Run the timing observer on complete, unmodified histories."""

import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

repo = Path(__file__).resolve().parents[3]
work = Path(sys.argv[1]).resolve()
out = work / "hourly"
out.mkdir(exist_ok=True)


def replay(i):
    args = ["run", f"p{i}.run", "--output", "daily"]
    options = {
        "cwd": work / "canonical/runs",
        "env": {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")},
    }
    raw = subprocess.check_output(
        [repo / "target/release/wepp-forest-rs", *args], **options
    )
    with (out / f"{i}.csv").open("wb") as stream:
        result = subprocess.check_output(
            [work / "timing/target/release/wepp-forest-rs", *args],
            stderr=stream,
            **options,
        )
    assert result == raw
    return i


with ThreadPoolExecutor(14) as pool:
    for i in pool.map(replay, pd.read_csv(work / "cases.csv").representative.unique()):
        print(i, flush=True)
