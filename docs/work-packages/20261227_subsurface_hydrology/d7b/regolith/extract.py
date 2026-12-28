"""Collect area, survey, model capacity limits and OFE terrain means."""

import hashlib
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq


def collect(r, destination, root, name, case, count, total):
    case = r / "forest/archive" / case
    data = []
    hashes = hashlib.sha256()

    def record(path):
        raw = path.read_bytes()
        hashes.update(hashlib.sha256(raw).digest())
        return raw.decode()

    for i in range(1, count + 1):
        keys = re.findall(r"/soils/(\d+)-", record(case / f"runs/p{i}.sol"))
        batch = next(
            pq.ParquetFile(case / f"hills/{i}/interchange/H.wat.parquet").iter_batches(
                batch_size=len(keys), columns=["Area", "OFE"], use_threads=False
            )
        ).to_pydict()
        assert batch["OFE"] == list(range(1, len(keys) + 1))
        for j, (key, area) in enumerate(zip(keys, batch["Area"]), 1):
            head = record(root / f"soils/{key}.sol").split("Any comments:")[0]
            rows = re.findall(r"^# +(\d+) +\S+ +(\d+\.\d+)", head, re.MULTILINE)
            data.append(
                {
                    "basin": name,
                    "hill": i,
                    "ofe": j,
                    "mukey": int(key),
                    "restriction": re.search(r"^# +type: (.*)", head, re.MULTILINE)[
                        1
                    ].strip(),
                    "area_m2": area,
                    "ssurgo_mm": int(float(rows[-1][1]) * 10),
                }
            )
    df = pd.DataFrame(data)
    print(name, len(df), df.area_m2.sum(), df.ssurgo_mm.unique(), hashes.hexdigest())
    assert len(df) == total and df.area_m2.min() > 0
    cells = np.load(r / name / "cells.npz")
    keys, idx, n = np.unique(cells["key"], return_inverse=True, return_counts=True)
    np.testing.assert_array_equal(keys, df.hill * 100 + df.ofe)
    grid = np.zeros((cells["y"].max() + 1, cells["x"].max() + 1), dtype=int)
    grid[cells["y"], cells["x"]] = idx + 1
    assert np.count_nonzero(grid) == n.sum()
    boundaries = np.r_[0, np.flatnonzero(np.diff(grid.ravel())) + 1, grid.size]
    np.savetxt(
        destination / (name + ".map"),
        np.vstack(
            [
                grid.shape,
                np.column_stack([grid.ravel()[boundaries[:-1]], np.diff(boundaries)]),
            ]
        ),
        fmt="%d",
    )
    df["pixels"] = n
    print(
        "OFE area differences m2",
        (df.area_m2 - n * (100 if name == "cedar" else 900)).abs().describe(),
    )
    for model in ["CESD", "ESD", "NASD"]:
        a = np.load(r / name / (model + ".npy"))
        df[model + "_mm"] = np.bincount(idx, weights=a) / n
        df[model + "_pixel_limit_mm"] = (
            np.bincount(idx, weights=np.minimum(1800, a)) / n
        )
        for label, mask in [
            ("under500", a < 500),
            ("over1800", a > 1800),
            ("zero", a == 0),
            ("at100", a == 100),
        ]:
            df[model + "_" + label] = np.bincount(idx[mask], minlength=len(df))
    return df


def main(r, c, b, out):
    out.mkdir(exist_ok=True)
    f = pd.concat(
        [
            collect(r, out, c, "cedar", "map", 864, 1904),
            collect(r, out, b, "blackwood", "blackwood", 601, 2335),
        ],
        ignore_index=True,
    )
    layers = pd.read_csv(r / "forest/limits.csv")
    np.testing.assert_allclose(layers.dz, layers.dz.round(), atol=0.001)
    layers.dz = layers.dz.round().astype(int)
    groups = layers.groupby(["basin", "hill", "ofe"], sort=False)
    profiles = {}
    ids = []
    for key, g in groups:
        row = tuple(
            g[["layer", "dz", "wp", "fc", "por", "cpm"]].itertuples(
                index=False, name=None
            )
        )
        ids.append(profiles.setdefault(row, len(profiles) + 1))
    assert list(groups.indices) == list(
        f[["basin", "hill", "ofe"]].itertuples(index=False, name=None)
    )
    f["profile"] = ids
    f["d6_mm"] = groups.dz.sum().values
    print("profiles", len(profiles))
    print(
        f[f.d6_mm != f.ssurgo_mm]
        .groupby(["basin", "mukey", "ssurgo_mm", "d6_mm"])
        .size()
    )
    assert (f.d6_mm == np.minimum(f.ssurgo_mm, 1800)).all()
    pd.DataFrame(
        [(i, *layer) for row, i in profiles.items() for layer in row],
        columns=["profile", "layer", "dz", "wp", "fc", "por", "cpm"],
    ).to_csv(out / "profiles.csv", index=False)
    f.to_csv(out / "terrain.csv", index=False, float_format="%.12g")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
