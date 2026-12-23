"""Read complete original-input Blackwood WAT and PASS records from the S8 archive."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

S8 = Path(__file__).resolve().parents[2] / "20261222_s8_blackwood"
DATES = pd.date_range("1980-01-01", "2025-12-31")
KEYS = np.column_stack([DATES.year, DATES.day_of_year])
COLUMNS = [
    "surface",
    "lateral",
    "tile",
    "base",
    "seep",
    "precip",
    "liquid",
    "et",
    "deep",
    "wat_surface",
    "wat_lateral",
    "soil",
    "swe",
    "ice",
]
WAT = [
    "OFE",
    "julian",
    "year",
    "P",
    "RM",
    "Q",
    "Ep",
    "Es",
    "Er",
    "Dp",
    "UpStrmQ",
    "SubRIn",
    "latqcc",
    "Total-Soil",
    "frozwt",
    "Snow-Water",
    "QOFE",
    "Tile",
    "Irr",
    "Area",
    "SoilWaterTotal",
]
PASS = ["year", "julian", "runvol", "sbrunv", "drrunv", "gwbfv", "gwdsv"]


def native_pass(path):
    records = []
    with path.open("rb") as f:
        for _ in range(5):
            next(f)
        for line in f:
            a = line.replace(b"NO EVENT", b"NOEVENT").split()
            if a[0] == b"EVENT":
                extra = next(f).split()
                x = [a[7], a[9], a[11], *extra[-2:]]
            elif a[0] == b"SUBEVENT":
                x = [0, a[4], a[6], a[7], a[8]]
            else:
                assert a[0] == b"NOEVENT"
                x = [0, 0, 0, a[3], a[4]]
            records.append([*a[1:3], *x])
    return np.asarray(records, dtype=float)


def read(root, h, model):
    native = root / f"260430/hills/{h}/output/H{h}"
    rust = root / f"hills/{h}/interchange"

    def table(name, cols):
        arr = pq.ParquetFile(rust / f"H.{name}.parquet").read(
            columns=cols, use_threads=False
        )
        return np.column_stack([arr[c].to_numpy() for c in cols]).astype(float)

    if model == "native":
        v = native_pass(native.with_suffix(".pass.dat"))
        data = np.loadtxt(
            native.with_suffix(".wat.dat"), skiprows=28, usecols=range(len(WAT))
        )
    else:
        v = table("pass", PASS)
        data = table(
            "wat", [c if c != "Total-Soil" else "Total-Soil Water" for c in WAT]
        )
    assert np.array_equal(v[:, :2], KEYS) and (v[:, 2:] >= 0).all()
    z = data.reshape(len(KEYS), -1, len(WAT))
    assert np.isfinite(z).all() and not z[:, :, 17:19].any()
    assert (z[:, :, 0] == np.arange(1, z.shape[1] + 1)).all()
    assert (z[:, :, [2, 1]] == KEYS[:, None, :]).all()
    area = z[0, :, 19]
    assert (z[:, :, 19] == area).all()

    def total(i):
        return (z[:, :, i] * area).sum(axis=1) / 1000

    return np.column_stack(
        [
            v[:, 2:],
            total(3),
            total(4),
            total(6) + total(7) + total(8),
            total(9),
            z[:, -1, 5] * area.sum() / 1000,
            z[:, -1, 12] * area[-1] / 1000,
            total(20),
            total(15),
            total(14),
        ]
    ), area


def extract(job):
    root, h, out = job
    a, area = read(root, h, "native")
    b, other = read(root, h, "s7")
    np.testing.assert_allclose(area, other, rtol=0, atol=0.1)
    np.save(out / f"{h}.npy", np.stack([a, b]))
    return len(area)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("rerun", type=Path)
    ap.add_argument("cache", type=Path)
    ap.add_argument("--workers", type=int, default=4)
    args = ap.parse_args()
    args.cache.mkdir(parents=True, exist_ok=False)
    with ProcessPoolExecutor(args.workers) as pool:
        counts = list(
            pool.map(extract, ((args.rerun, h, args.cache) for h in range(1, 602)))
        )
    assert sum(counts) == 2335
    print("Verified 601 histories, 2335 OFEs, 16802 days per model")
