"""Paired 46-year station runs. Reuse the previous audit, climate and controls."""

import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from compile_study import HERE, LIMITS

# isort: split
from run_study import KEYS, SITES, compare, cpu, one, verify

LAWS = ["cutoff", *LIMITS]
ARMS = ["zero", "pore"]


def run(args):
    work, stations, controls, site, key, arm, index, laws = args
    rows = []
    for rep in range(3):
        offset = (index + rep) % len(laws)
        for law in laws[offset:] + laws[:offset]:
            base = work / law
            folder = base / str(site) / key / arm
            if rep == 0:
                folder.mkdir(parents=True)
                for file in (controls / str(site) / key / arm).iterdir():
                    if file.is_file() and file.suffix != ".log":
                        assert (
                            file.read_bytes()
                            == (stations / str(site) / file.name).read_bytes()
                        )
                        shutil.copyfile(file, folder / file.name)
            exe = (controls if law == "cutoff" else base) / arm
            target = "repeat" if rep else "out"
            with (folder / f"run{rep}.log").open("w") as log:
                start = cpu()
                clock = time.monotonic()
                subprocess.run(
                    [exe, "hillslopes", target, key + ".toml", "--threads", "1"],
                    cwd=folder,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
                wall = time.monotonic() - clock
                elapsed = cpu() - start
            if rep or law == "cutoff":
                ref = folder if rep else controls / str(site) / key / arm
                compare(folder / target, ref / "out")
                if rep:
                    shutil.rmtree(folder / target)
            rows.append(
                {
                    "site": site,
                    "mode": key[0],
                    "case": key[2:],
                    "arm": arm,
                    "law": law,
                    "rep": rep + 1,
                    "cpu_s": elapsed,
                    "wall_s": wall,
                }
            )
        print(site, key, arm, rep + 1, "verified", flush=True)
    return rows


if __name__ == "__main__":
    work, stations, controls = (Path(p).resolve() for p in sys.argv[1:4])
    tracked = "tracked" in sys.argv[4:]
    laws = ["tracked"] if tracked else LAWS
    verify(stations)
    sites = [784, *[k for k in SITES.index if k != 784]]
    cases = [
        (s, m, k)
        for s in sites
        for k in ["hp-daily", *[j for j in KEYS if j != "hp-daily"]]
        for m in "DS"
    ]
    with ProcessPoolExecutor(12) as pool:
        if "audit" in sys.argv[4:]:
            args = [
                (work / law, stations, s, m, k, 0, True)
                for s, m, k in cases
                for law in laws
                if law != "cutoff"
            ]
            list(pool.map(one, args))
        else:
            jobs = [(s, m + "-" + k, a) for s, m, k in cases for a in ARMS]
            results = pool.map(
                run,
                [(work, stations, controls, *j, i, laws) for i, j in enumerate(jobs)],
            )
            pd.DataFrame(row for group in results for row in group).to_csv(
                HERE / ("tracked_timing.csv" if tracked else "timing.csv"),
                index=False,
                float_format="%.6f",
            )
