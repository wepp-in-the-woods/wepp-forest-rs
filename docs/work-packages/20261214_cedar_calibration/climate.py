"""Weight the daily GridMET precipitation series using the staged slopes."""

import hashlib
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
import pandas as pd
from run import HILLS
from score import DAYS, TRAIN, gauge


def weighted(src):
    areas = defaultdict(float)
    files = {}
    for i in [*HILLS, "w0"]:
        cli = src / f"p{i}.cli"
        digest = hashlib.sha256(cli.read_bytes()).digest()
        files[digest] = cli
        lines = (src / f"p{i}.slp").read_text().splitlines()
        if i == "w0":
            area = sum(
                float(lines[j].split()[1]) * float(lines[j + 1].split()[1])
                for j in range(2, 2 + 3 * int(lines[1]), 3)
            )
        else:
            area = float(lines[2].split()[1]) * sum(
                float(lines[j].split()[1]) for j in range(3, 3 + 2 * int(lines[1]), 2)
            )
        areas[digest] += area
    p = np.zeros(len(DAYS))
    print(len(files), "weather files,", sum(areas.values()), "m²")
    for key, area in areas.items():
        weather = np.loadtxt(
            files[key], skiprows=15, usecols=(0, 1, 2, 3), max_rows=len(DAYS)
        )
        assert np.array_equal(
            weather[:, :3], np.column_stack((DAYS.day, DAYS.month, DAYS.year))
        )
        p += area * weather[:, 3]
    return pd.Series(p / sum(areas.values()), index=DAYS, name="p_mm")


if __name__ == "__main__":
    src, work = map(Path, sys.argv[1:])
    p = weighted(src)
    p.to_csv(work / "precip.csv")
    obs, _ = gauge(work)
    print(
        "Mean annual P and gauge yield (mm)",
        p.loc[TRAIN].sum() / 13,
        obs.loc[TRAIN].sum() * 86400 / (7.93 * 1609.344**2 / 1000) / 13,
    )
