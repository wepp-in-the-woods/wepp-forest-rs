"""Run the selected histories with the production binary in fresh output directories."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root, kamloops, connected = [Path(arg).resolve() for arg in sys.argv[1:]]
binary = Path("target/release/wepp-forest-rs").resolve()


def run(case):
    dest = root / "new" / case
    dest.mkdir(parents=True)
    if case in ("45", "standard"):
        file = kamloops / "runs" / ("h45.toml" if case == "45" else "std45.toml")
    else:
        shutil.copytree(connected / "control" / case / "runs", dest / "runs")
        file = dest / "runs/hill.toml"
        if case in ("1617", "1660"):
            old = connected / "control" / case / "budget.csv"
            assert str(old) in file.read_text()
            file.write_text(
                file.read_text().replace(str(old), str(dest / "budget.csv"))
            )
    with (dest / "log").open("wb") as log:
        subprocess.run(
            [binary, "hillslopes", "out", file, "--threads", "1"],
            cwd=dest,
            stderr=log,
            check=True,
        )
    print(case, flush=True)


with ThreadPoolExecutor(8) as pool:
    list(
        pool.map(
            run,
            [
                "1143",
                "485",
                "45",
                "1",
                "925",
                "1617",
                "1660",
                "1641",
                "459",
                "standard",
            ],
        )
    )
