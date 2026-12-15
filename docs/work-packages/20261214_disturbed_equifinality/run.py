"""Pair native ELEMENT with all daily Rust records and audit the scratch grid."""

import csv
import io
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

import numpy as np

repo = Path(__file__).resolve().parents[3]


def native(folder, first, last):
    origin = date(first, 1, 1)
    length = (date(last, 1, 1) - origin).days
    result = np.zeros((length, 3))
    seen = set()
    with (folder / "element.dat").open() as f:
        next(f)
        next(f)
        for row in f:
            if not row.strip():
                continue
            fields = row.split()
            ofe, day, month, year = map(int, fields[:4])
            j = (date(year + first - 1, month, day) - origin).days
            assert ofe == 1 and j not in seen and 0 <= j < length
            seen.add(j)
            result[j] = [float(fields[k]) for k in (5, 7, 23)]
    assert len(seen) >= 24 * (last - first)
    assert np.isfinite(result).all() and result.min() >= 0
    return result


def read(raw):
    data = np.loadtxt(
        io.BytesIO(raw), delimiter=",", skiprows=1, usecols=(0, 1, 2, 4, 18, 17)
    )
    assert (data[:, 0] == 1).all() and np.array_equal(data[:, 1:3], dates)
    assert np.isfinite(data).all() and data.min() >= 0
    return data[:, 3:]


def case(i):
    folder = work / ("forest-now" if "current" in sys.argv[4:] else "april") / str(i)
    old = native(folder, first, last)
    np.savetxt(folder / "peaks", old[:, 1], fmt="%.3f")
    args = ["run", f"p{i}.run", "--output", "daily"]
    clean = subprocess.check_output(
        [repo / "target/release/wepp-forest-rs", *args], env=env, cwd=source
    )
    rust = read(clean)
    params = dict(env, OLD_PEAK=str(folder / "peaks"))
    grid = matrix and "current" not in sys.argv[4:]
    if grid:
        params["GRID"] = "1"
    with (folder / "probe.csv").open("wb") as stream:
        observed = subprocess.check_output(
            [eq / "probe/target/release/wepp-forest-rs", *args],
            env=params,
            cwd=source,
            stderr=stream,
        )
    assert clean == observed
    trace = folder / "probe.csv"
    w = 128 if grid else 3
    data = (
        np.loadtxt(trace, delimiter=",", ndmin=2)
        if trace.stat().st_size
        else np.empty((0, w))
    )
    idx = data[:, 0].astype(int)
    assert np.array_equal(idx, np.flatnonzero(rust[:, 1] > 0))
    assert np.array_equal(data[:, 1], rust[idx, 2])
    assert (rust[rust[:, 1] == 0, 2] == 0).all()
    if grid:
        assert np.array_equal(data[:, 65], data[:, 1])
        assert np.isfinite(data[:, 3:]).all()
    np.savez_compressed(folder / "result.npz", rust=rust, old=old, grid=data)
    return i


if __name__ == "__main__":
    eq, work, source = (Path(p).resolve() for p in sys.argv[1:4])
    matrix = work == eq
    first, last = (2000, 2100) if matrix else (1980, 1993)
    origin = date(first, 1, 1)
    length = (date(last, 1, 1) - origin).days
    dates = np.array(
        [
            ((d := origin + timedelta(days=j)).year - first + 1, d.timetuple().tm_yday)
            for j in range(length)
        ]
    )
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}

    ids = (
        [
            int(row["id"])
            for row in csv.DictReader((eq / "cases.csv").open())
            if row["representative"] == row["id"]
        ]
        if matrix
        else list(range(1, 587))
    )
    with ThreadPoolExecutor(14) as pool:
        for i in pool.map(case, ids):
            print(i, flush=True)
