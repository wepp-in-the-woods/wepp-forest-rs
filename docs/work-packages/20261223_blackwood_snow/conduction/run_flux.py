"""Offline matched hours and continuous snow-only histories."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from weather import HERE, jobs

# isort: split
from measure_load import DATES


def run(item):
    work, site, mode, case = item
    folder = work / str(site) / (mode + "-" + case)
    c = pd.read_parquet(folder / (case.split("-")[1] + ".cli.parquet"))
    assert (
        pd.to_datetime({"year": c.year, "month": c.month, "day": c.day_of_month})
        == DATES
    ).all()
    gate = c.tmax_c.astype("f4") + c.tmin_c.astype("f4") >= 0
    gate.to_numpy(dtype="u1").tofile(folder / "gate.bin")
    subprocess.run([work / mode, folder], check=True)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    for mode, opts in [("D", []), ("S", ["--cfg", "standard"])]:
        subprocess.run(
            [
                "rustc",
                "--edition",
                "2024",
                "-O",
                *opts,
                HERE / "replay_flux.rs",
                "-o",
                work / mode,
            ],
            check=True,
        )
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(run, [(work, *j) for j in jobs()]))
