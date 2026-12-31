"""Rebuild the wet-hour evidence from the climate package's six airport archives."""

import hashlib
import io
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
CLIMATE = HERE.parents[1] / "20261225_climate_v2/hourly"
sys.path.insert(0, str(CLIMATE))
from airports import DATES, SITES, prepare
from evaluate import probe


def station(site, offset, cache, paired, work):
    job = work / site
    job.mkdir(exist_ok=True)
    obs, keep = prepare(cache, job, site, offset)
    file = paired / site / "daily.cli.parquet"
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    assert f"{site} daily {digest}" in (CLIMATE / "inputs.txt").read_text().splitlines()
    output = subprocess.check_output([work / "air", file])
    profile = np.loadtxt(io.BytesIO(output), delimiter=",").reshape(len(DATES), 24, 3)
    air, h4, flags = profile[keep.to_numpy()].reshape(-1, 3).T
    assert flags.all()
    assert np.array_equal(obs.day, np.repeat(DATES[keep], 24))
    obs["smoothed_c"] = air
    obs["h4_fraction"] = h4
    obs["daily_dew_c"] = obs.groupby("day").dwpc.transform("mean")
    wet = obs.loc[obs.p01m.gt(0)].copy()
    for name, t, d in [
        ("scalar", wet.smoothed_c, wet.daily_dew_c),
        ("measured", wet.tmpc, wet.dwpc),
    ]:
        wet[name + "_fraction"] = probe(work / "partition", [t, d])[:, 0]
    wet["utc"] = wet.valid.dt.floor("h").dt.strftime("%Y-%m-%dT%HZ")
    wet["observed"] = wet.phase.map({0: "rain", 1: "snow"}).fillna("unknown")
    return wet.rename(columns={"tmpc": "air_c", "dwpc": "dew_c"})[
        [
            "station",
            "utc",
            "observed",
            "air_c",
            "dew_c",
            "smoothed_c",
            "daily_dew_c",
            "scalar_fraction",
            "h4_fraction",
            "measured_fraction",
        ]
    ]


if __name__ == "__main__":
    cache, paired, work = map(Path, sys.argv[1:])
    records = [station(k, v, cache, paired, work) for k, v in SITES.items()]
    pd.concat(records).to_csv(work / "wet.csv", index=False, float_format="%.10g")
