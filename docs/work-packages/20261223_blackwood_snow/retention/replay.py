"""Run the isolated one-OFE probe against completed station histories."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "air"))
from measure import DATES, KEYS, SITES, observations

FIELDS = [
    "date",
    "id",
    "hour",
    "d0",
    "rho0",
    "age0",
    "avg",
    "temp",
    "dew",
    "h4",
    "rad",
    "wind",
    "cover",
    "cloud",
    "p",
    "rain",
    "a",
    "b",
    "c",
    "d",
    "melt",
    "drainage",
    "held",
    "rm",
    "depth",
    "rho",
    "age",
]
CODES = DATES.year * 1000 + DATES.day_of_year
SPRING = (DATES.year >= 1983) & DATES.month.isin([3, 4, 5])


def water(path):
    t = pd.read_parquet(
        path / "interchange/H.wat.parquet",
        columns=["year", "julian", "Snow-Water", "P", "RM"],
    )
    np.testing.assert_array_equal(t.year.astype(int) * 1000 + t.julian, CODES)
    return t.set_index(DATES)


def stream(path):
    f = np.memmap(path / "hours.bin", dtype="<f8", mode="r").reshape(
        -1, 24, len(FIELDS)
    )
    return f


def windows(root, site):
    obs = observations(site).reindex(DATES)
    # Same windows across all eight runs. Never condition the replay on
    # observed loss or the direction of the simulated response.
    tables = [water(root / str(site) / f"{m}-{k}") for m in "DS" for k in KEYS]
    pack = np.logical_and.reduce([a["Snow-Water"].shift() > 0 for a in tables])
    dry = np.logical_and.reduce([a.P == 0 for a in tables])
    wet = np.logical_and.reduce([a.P > 0 for a in tables])
    keep = pack & dry & SPRING & (obs.obs_p == 0) & (obs.obs_swe.shift() > 0)
    df = pd.DataFrame(index=DATES)
    df["date"] = CODES
    df["kind"] = np.select(
        [keep & ~keep.shift(fill_value=False), keep, wet & pack & (DATES.year >= 1983)],
        [1, 2, 4],
        0,
    )
    df["swe"] = obs.obs_swe.shift().fillna(0)
    return df[df.kind > 0].copy()


def replay(work, root, site, mode, cases):
    source = root / str(site)
    target = work / str(site)
    target.mkdir(exist_ok=True)
    starts = cases.copy()
    starts[["depth", "density", "age"]] = np.nan
    for k in KEYS:
        name = mode + "-" + k
        folder = target / name
        folder.mkdir()
        if site == 848:
            (folder / "ward").touch()
        for item in source.iterdir():
            if item.is_file() and item.name.endswith(
                (".cli.parquet", ".sol", ".man", ".slp", ".txt", name + ".toml")
            ):
                shutil.copyfile(item, folder / item.name)
        starts.to_csv(
            folder / "starts.txt", sep=" ", na_rep="nan", index=False, header=False
        )
        with (folder / "run.log").open("w") as log:
            subprocess.run(
                [
                    work / "src/target/release/wepp-forest-rs",
                    "hillslopes",
                    "out",
                    name + ".toml",
                    "--threads",
                    "1",
                ],
                cwd=folder,
                check=True,
                stdout=log,
                stderr=subprocess.STDOUT,
            )
        for suffix in ("H195.hbp", "interchange/H.wat.parquet"):
            assert (source / name / suffix).read_bytes() == (
                folder / "out" / suffix
            ).read_bytes(), name
        f = stream(folder)
        day = f[:, 0, :]
        main = day[day[:, 1] == 0]
        if k == KEYS[0]:
            anchor = pd.DataFrame(main[:, 3:6], index=main[:, 0])
            starts[["depth", "density", "age"]] = anchor.loc[starts.date].to_numpy()
        for tag in (1, 2, 3, 4, 5):
            keys = starts.date[starts.kind == 4 if tag == 4 else starts.kind < 4]
            np.testing.assert_array_equal(day[day[:, 1] == tag, 0], keys)
        print(site, name, len(main) * 24, "hours, WAT and HBP identical", flush=True)


if __name__ == "__main__":
    work, root = [Path(s).resolve() for s in sys.argv[1:3]]
    with ThreadPoolExecutor(8) as pool:
        jobs = []
        for site in SITES.index:
            cases = windows(root, site)
            for mode in "DS":
                jobs.append(pool.submit(replay, work, root, site, mode, cases))
        for job in jobs:
            job.result()
