"""Recover physical snow depth from archived Rust HBP, checking SWE against WAT."""

import argparse
import hashlib
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from stocks import AREA, DATES, HERE, INDEX, MODES

sys.path.insert(0, str(HERE.parent / "balance"))
from extract import S12, snow_fields


def extract(job):
    path, n, digest = job
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == digest
    return snow_fields(data, n).reshape(-1, n, 2)[INDEX]


def main(archive, folder):
    stocks = np.load(folder / "stocks.npz")
    assert np.array_equal(stocks["dates"], DATES.strftime("%Y-%m-%d"))
    depths = {}
    for mode in ("D", "S"):
        name = MODES[mode]
        manifest = pd.read_csv(S12 / f"{name}-passes.csv", index_col="hill")
        root = archive / "P25/full" / name / "hills"
        jobs = [
            (root / f"{h}/H{h}.hbp", len(g), manifest.at[h, "hbp_sha256"])
            for h, g in AREA.groupby("hill")
        ]
        with ProcessPoolExecutor(4) as pool:
            values = np.concatenate(list(pool.map(extract, jobs)), axis=1)
        depth, density = values[:, :, 0], values[:, :, 1]
        # Same binary32 and half-nanometre publication bound as balance/extract.py.
        u = np.finfo(np.float32).eps.item() / 2
        bound = (1 / (1 - u) ** 3 - 1) * stocks[mode] + 0.5e-9 * density
        assert (np.abs(depth * density - stocks[mode]) <= bound).all()
        depths[mode] = depth
        print(mode, "checked", depth.size, "OFE-days", flush=True)
    np.savez_compressed(folder / "depth.npz", **depths)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("folder", type=Path)
    args = p.parse_args()
    main(args.archive, args.folder)
