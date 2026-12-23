"""Check whether the opening within-reach distribution matters in the scoring weeks."""

import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
from compare import CENTERS

archive, out = map(Path, sys.argv[1:])
source = (out / "volume60.rs").read_text()
needle = "cells: vec![ch.r.storage]"
assert source.count(needle) == 1
for mode, cells in [("up", "ch.r.storage,0."), ("down", "0.,ch.r.storage")]:
    path = out / f"{mode}.rs"
    path.write_text(source.replace(needle, f"cells: vec![{cells}]"))
    subprocess.run(
        ["rustc", "--edition=2024", "-O", "-A", "warnings", path, "-o", out / mode],
        check=True,
    )


def run(job):
    mode, event, h = job
    folder = out / event / f"{mode}-{h}"
    folder.mkdir()
    subprocess.run(
        [out / mode, archive / ("n" + h) / "snap", event, folder], check=True
    )
    baseline = out / event / f"volume-{h}-60"
    days = pd.read_csv(folder / "days.csv")
    date = pd.Timestamp(CENTERS[event])
    i = days.index[(days.year == date.year) & (days.day == date.day_of_year)].item()

    def q(p):
        return (
            pd.read_csv(p / "flow.csv", usecols=["outlet_m3_s"])
            .to_numpy()
            .reshape(-1, 1440)
        )

    delta = abs(q(folder) - q(baseline))
    return mode, event, h, delta[0].max(), delta[i - 3 : i + 4].max()


with ThreadPoolExecutor(max_workers=6) as pool, (out / "opening.csv").open("w") as file:
    w = csv.writer(file, lineterminator="\n")
    w.writerow(
        ["half", "event", "history", "max_abs_first_day_m3_s", "max_abs_week_m3_s"]
    )
    w.writerows(
        pool.map(
            run,
            [
                (mode, event, h)
                for mode in ["up", "down"]
                for event in CENTERS
                for h in ["040", "100"]
            ],
        )
    )
