"""Repeat D5 reductions on private regular files. Never reduce in an archive."""

import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd
from instrument import ARCHIVE, BASE, sha

sys.path.insert(0, str(BASE / "d5"))
import swap_results
from inspect_planes import home, jobs, one


def local_copy(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    assert not dst.exists()
    subprocess.run(["cp", "-RL", "--reflink=auto", src, dst], check=True)


def check(task):
    root, j = task
    src = home(ARCHIVE, j)
    dst = home(root, j)
    dst.mkdir(parents=True)
    for name in [
        "runs",
        "trial",
        "study-arm",
        "inflow",
        "1.err",
        "hills/1/H1.hbp",
        "hills/1/interchange/H.wat.parquet",
        "hills/1/interchange/H.pass.parquet",
    ]:
        local_copy(src / name, dst / name)
    expected = pd.read_parquet(src / "summary.parquet")
    if j[1] == 2 and j[4] == 40:
        other = home(ARCHIVE, (*j[:-1], True))
        copy = home(root, (*j[:-1], True))
        for name in [
            "runs",
            "trial",
            "study-arm",
            "inflow",
            "1.err",
            "hills/1/H1.hbp",
            "hills/1/interchange/H.wat.parquet",
            "hills/1/interchange/H.pass.parquet",
        ]:
            local_copy(other / name, copy / name)
    result = one((root, j))
    pd.testing.assert_frame_equal(
        expected, pd.read_parquet(dst / "summary.parquet"), check_exact=True
    )
    names = [
        "1.err",
        "hills/1/H1.hbp",
        "hills/1/interchange/H.wat.parquet",
        "hills/1/interchange/H.pass.parquet",
        "summary.parquet",
    ]
    return *result, [
        str(dst.relative_to(root)),
        result[0]["deck"],
        *(sha(src / x) for x in names),
    ]


def crossed(task):
    root, n, h = task
    for name in [
        "stocks",
        "1.err",
        "hills/1/H1.hbp",
        "hills/1/interchange/H.wat.parquet",
        "hills/1/interchange/H.pass.parquet",
    ]:
        rel = f"mapped/{n}-{h}/{name}"
        local_copy(ARCHIVE / rel, root / rel)
    return swap_results.one(task)


def main(work):
    root = work / "recheck"
    root.mkdir()
    local_copy(ARCHIVE.parent / "d1/hourly", work / "d1/hourly")

    def verify(key, rows):
        ref = BASE / "d5" / f"{key}.csv"
        path = root / ref.name
        frame = pd.DataFrame(rows, columns=pd.read_csv(ref, nrows=0).columns)
        frame.to_csv(path, index=False, float_format="%.12g")
        if ref.read_bytes() != path.read_bytes():
            pd.testing.assert_frame_equal(
                pd.read_csv(path), pd.read_csv(ref), check_exact=True
            )

    with ProcessPoolExecutor(6) as pool:
        half = [
            (b, 0.5, 8, "D", n, False)
            for n in [160, 80, 40]
            for b in ["blackwood", "cedar"]
        ]
        records = []
        for keys, seq in [
            (("half", "half_events"), half),
            (("planes", "storms"), [j for j in jobs() if not j[-1]]),
        ]:
            data = list(pool.map(check, [(root, j) for j in seq]))
            verify(keys[0], [x[0] for x in data])
            verify(keys[1], [item for x in data for item in x[1]])
            records.extend(x[3] for x in data)
        verify("regroup", [item for x in data for item in x[2]])
        from itertools import product

        verify(
            "swap",
            list(pool.map(crossed, product([root], [40, 80, 160], [40, 80, 160]))),
        )
    pd.DataFrame(
        records, columns=["run", "inputs", "trace", "hbp", "wat", "pass", "summary"]
    ).to_csv(work / "manifest.csv", index=False)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
