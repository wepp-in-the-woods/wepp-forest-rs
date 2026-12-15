"""Check the previous best parameters with frost off and on via Rust H.wat."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run import ENV, HILLS, RUST
from score import DAYS


def group(root, ids):
    with TemporaryDirectory() as tmp:
        dest = Path(tmp) / "sample"
        args = [item for i in ids for item in (str(i), f"p{i}.run")]
        subprocess.run(
            [RUST, "hillslopes", dest, "--write-pass", "--forest-sources", *args],
            cwd=root / "runs",
            env=ENV,
            check=True,
            stdout=subprocess.DEVNULL,
        )
        for i in ids:
            name = f"H{i}.hbp"
            assert (dest / name).read_bytes() == (
                root / "output" / name
            ).read_bytes(), name
        data = pd.read_parquet(
            dest / "interchange/H.wat.parquet",
            columns=[
                "wepp_id",
                "ofe_id",
                "year",
                "julian",
                "frozwt",
                "Snow-Water",
                "Area",
            ],
        )
    assert set(ids) == set(data.wepp_id)
    result = np.zeros((len(DAYS), 4))
    n = 0
    for _, d in data.groupby(["wepp_id", "ofe_id"]):
        assert np.array_equal(d.year, DAYS.year) and np.array_equal(
            d.julian, DAYS.dayofyear
        )
        assert d.Area.nunique() == 1 and d.Area.iloc[0] > 0
        frozen = d.frozwt.to_numpy()
        snow = d["Snow-Water"].to_numpy()
        assert (frozen >= 0).all() and (snow >= 0).all()
        result += d.Area.iloc[0] * np.column_stack((frozen, snow, frozen > 0, snow > 0))
        n += 1
    return (
        n,
        data.Area.sum() / len(DAYS),
        data.loc[data.frozwt > 0, "wepp_id"].nunique(),
        result,
    )


def summarize(root, dest, workers):
    total = np.zeros((len(DAYS), 4))
    area = ofes = icy = 0
    # Use small groups so only a fraction of the daily histories reside in memory.
    groups = [HILLS[j : j + 6] for j in range(0, len(HILLS), 6)]
    with ThreadPoolExecutor(workers) as pool:
        for i, (n, a, k, rows) in enumerate(
            pool.map(lambda ids: group(root, ids), groups), 1
        ):
            ofes += n
            area += a
            icy += k
            total += rows
            if i % 12 == 0:
                print(i * 6, ofes, icy, flush=True)
    assert ofes == 1904
    print(f"{area} m², {icy} hillslopes with frozen water")
    df = pd.DataFrame(
        total / area,
        index=DAYS,
        columns=["frozen_mm", "swe_mm", "frozen_fraction", "snow_fraction"],
    )
    df.to_csv(dest, float_format="%.12g")


if __name__ == "__main__":
    summarize(Path(sys.argv[1]).resolve(), Path(sys.argv[2]), int(sys.argv[3]))
