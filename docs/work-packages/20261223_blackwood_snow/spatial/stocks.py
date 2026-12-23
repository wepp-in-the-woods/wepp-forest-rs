"""Extract the Blackwood S12 SWE fields on the dates surrounding the grid acquisitions."""

import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
AREA = pd.read_csv(HERE.parents[1] / "20261222_s8_blackwood/calibration/areas.csv")
MODES = {"D": "distributed", "S": "standard", "F": "260430"}
HISTORY = pd.date_range("1980-01-01", "2025-12-31")
# Include both sides of the remote sensing times, which need not be at midnight.
DATES = pd.DatetimeIndex(
    [
        t
        for start, end in [
            ("2017-01-05", "2017-01-10"),
            ("2018-04-04", "2018-04-09"),
            ("2022-03-09", "2022-03-11"),
            ("2022-04-07", "2022-04-09"),
            ("2022-05-13", "2022-05-14"),
        ]
        for t in pd.date_range(start, end)
    ]
)
INDEX = HISTORY.get_indexer(DATES)


def extract(job):
    archive, h, n = job
    result = []
    for mode, folder in MODES.items():
        if mode == "F":
            path = archive / f"260430/hills/{h}/output/H{h}.wat.dat"
            a = np.loadtxt(path, skiprows=28, usecols=(0, 1, 2, 19, 15))
        else:
            path = archive / f"P25/full/{folder}/hills/{h}/interchange/H.wat.parquet"
            t = pq.ParquetFile(path).read(
                columns=["OFE", "julian", "year", "Area", "Snow-Water"],
                use_threads=False,
            )
            a = np.column_stack([c.to_numpy() for c in t.columns]).astype(float)
        a = a.reshape(len(HISTORY), n, 5)[INDEX]
        assert (a[:, :, 0] == np.arange(1, n + 1)).all()
        assert (a[:, :, 1] == DATES.day_of_year.to_numpy()[:, None]).all()
        assert (a[:, :, 2] == DATES.year.to_numpy()[:, None]).all()
        assert (a[:, :, 3] == a[0, :, 3]).all() and (a[:, :, 4] >= 0).all()
        result.append(a[:, :, 3:])
    return np.stack(result)


def main(archive, out):
    jobs = [(archive, h, len(g)) for h, g in AREA.groupby("hill")]
    with ProcessPoolExecutor(4) as pool:
        values = np.concatenate(list(pool.map(extract, jobs)), axis=2)
    assert values.shape == (3, len(DATES), 2335, 2)
    for mode, v in zip(MODES, values, strict=True):
        area = v[0, :, 0]
        np.testing.assert_allclose(area, AREA.area_m2, rtol=0, atol=0.1)
        ref = pd.read_csv(archive / f"{mode}.csv", index_col="date", parse_dates=True)
        np.testing.assert_allclose(
            v[:, :, 1] @ area / AREA.area_m2.sum(), ref.loc[DATES, "swe"], rtol=1e-11
        )
        print(mode, "reproduced archived SWE on", len(DATES), "dates")
    np.savez_compressed(
        out,
        dates=DATES.strftime("%Y-%m-%d").to_numpy(dtype=str),
        **dict(zip(MODES, values[:, :, :, 1], strict=True)),
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("archive", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    main(args.archive, args.output)
