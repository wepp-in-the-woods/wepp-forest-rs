"""Manual Rule prefix. Record actual bottom debits and compare with HBP 3.0."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq


def collect(runs, passes, exe, dest):
    days = 4749
    reaches = np.loadtxt(runs / "pw0.str", dtype=int, skiprows=1)[:, 1:4]
    dest.mkdir()
    files = dest / "runs"
    files.mkdir()
    for path in (runs.parent / "hills").iterdir():
        if path.name.endswith(".toml"):
            (files / path.name).write_text(
                path.read_text().replace("years = 46", "years = 13")
            )
        else:
            (files / path.name).symlink_to(path.resolve())

    def hill(i):
        if not i:
            return 0
        result = subprocess.run(
            [exe, "write-pass", files / f"p{i}.run.toml"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.PIPE,
            check=True,
        )
        hourly = np.zeros((days, 24))
        daily = np.zeros(days)
        for line in result.stderr.splitlines():
            if line.startswith(b"clock "):
                _, day, amount, raw = line.split(b" ", 3)
                k = int(day)
                daily[k] = float(amount)
                hourly[k] = np.fromstring(raw[1:-1].decode(), sep=",")
        projection = pq.read_table(
            passes / f"interchange/H{i}.recharge.parquet",
            columns=["bottom_drainage_m3"],
        )
        np.testing.assert_array_equal(daily, projection.column(0).to_numpy())
        assert (hourly >= 0).all()
        np.testing.assert_allclose(hourly.sum(axis=1), daily, rtol=1e-12)
        return hourly

    # Stick to network order and bound memory to a few reaches at once.
    def reach(group):
        return sum(hill(i) for i in group if i)

    with (
        ThreadPoolExecutor(max_workers=8) as pool,
        (dest / "hourly.bin").open("xb") as out,
    ):
        for i, a in enumerate(pool.map(reach, reaches), 1):
            if isinstance(a, int):
                a = np.zeros((days, 24))
            a.astype("<f8").tofile(out)
            print("reach", i, flush=True)


if __name__ == "__main__":
    collect(*map(Path, sys.argv[1:]))
