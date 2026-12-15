"""Sum sediment delivered to the channel network by all Blackwood hillslopes."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from route import flows, run

base, work = map(Path, sys.argv[1:])
days = pd.date_range("1980-01-01", "1992-12-31", name="date")
summary = pd.DataFrame(index=days)


def read_passes(name):
    path = work / f"{name}.csv"
    with path.open("wb") as stream:
        subprocess.run(
            [
                run.RUST,
                "pass-boundary",
                base / name / "runs/pw0.run",
                "--forest-sources",
            ],
            env=run.ENV,
            stdout=stream,
            check=True,
        )
    total = np.zeros(len(days))
    surface = np.zeros(len(days))
    seen = set()
    for part in pd.read_csv(
        path,
        chunksize=20 * len(days),
        usecols=["year", "day", "hill", "sediment_kg", "surface_m3"],
    ):
        ids = part.hill.to_numpy().reshape(-1, len(days))
        assert (ids == ids[:, 0, None]).all()
        assert len(set(ids[:, 0])) == len(ids) and not seen.intersection(ids[:, 0])
        seen.update(ids[:, 0])
        assert np.array_equal(part.year, np.tile(days.year, len(ids)))
        assert np.array_equal(part.day, np.tile(days.dayofyear, len(ids)))
        mass = part.sediment_kg.to_numpy().reshape(ids.shape)
        assert np.isfinite(mass).all() and (mass >= 0).all()
        total += mass.sum(axis=0)
        runoff = part.surface_m3.to_numpy().reshape(ids.shape)
        assert np.isfinite(runoff).all() and (runoff >= 0).all()
        assert (mass[runoff == 0] == 0).all()
        surface += runoff.sum(axis=0)
    assert seen == set(range(1, 587))
    return name, total, surface


with ThreadPoolExecutor(5) as pool:
    for name, total, surface in pool.map(read_passes, ("control", "k75", *flows)):
        summary[name] = total
        summary[name + "_surface_m3"] = surface
        print(name, total.sum(), surface.sum(), flush=True)
summary.to_csv(work / "boundary.csv", float_format="%.15g")
