"""Matched 46-year hillslope sensitivity to the original 10:1 horizon group."""

import argparse
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from ratios import edit

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "spring"))
from extract import DATES, KEYS, PASS, native_pass
from study import SITES

HILLS = [72, 417, 341, 90, 7]
RATIOS = [1, 25, 10, 5, 2, 0.5]


def run(job):
    h, k, m = job
    base = a.cal / "spring/full"
    directory = a.work / f"panel/{m}/{h}/{k}"
    runs = directory / "runs"
    folder = directory / "output"
    soil = Path(f"p{h}.sol")
    name = f"H{h}"
    record = directory / "complete"
    if not record.exists():
        runs.mkdir(exist_ok=True, parents=True)
        native = a.cal.parent / f"260430/hills/{h}/runs"
        if m == "F":
            shutil.copytree(native, runs, dirs_exist_ok=True)
            folder.mkdir(exist_ok=True)
            command = [a.forest]
        else:
            mode = "distributed" if m == "D" else "standard"
            control = base / mode / "runs"
            for suffix in ["man", "sol", "slp", "cli", "run.toml"]:
                shutil.copy(control / f"p{h}.{suffix}", runs)
            for file in ["gwcoeff.txt", "pmetpara.txt"]:
                shutil.copy(control / file, runs)
            binary = a.work / "B/full/model" if m == "B" else base / "model"
            command = [
                binary,
                "hillslopes",
                folder,
                runs / f"p{h}.run.toml",
                "--threads",
                "1",
            ]
        assert (runs / soil).read_bytes() == (native / soil).read_bytes()
        counts = edit(native / soil, runs / soil, k)
        if k == 10:
            assert (runs / soil).read_bytes() == (native / soil).read_bytes()
        with (
            (directory / "log").open("wb") as log,
            (native / f"p{h}.run").open("rb") as card,
        ):
            subprocess.run(
                command, cwd=runs, stdin=card, stderr=log, stdout=log, check=True
            )
        if m == "F":
            assert (
                "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
                in (directory / "log").read_text()
            )
        record.write_text(str(counts))
    if m == "F":
        data = native_pass(folder / f"{name}.pass.dat")
        if k == 10:
            ref = native_pass(a.cal.parent / f"260430/hills/{h}/output/{name}.pass.dat")
            np.testing.assert_array_equal(data, ref)
    else:

        def read(path):
            return (
                pq.ParquetFile(path / "interchange/H.pass.parquet")
                .read(columns=PASS, use_threads=False)
                .to_pandas()
                .to_numpy()
            )

        data = read(folder)
        if k == 10:
            donor = {
                "B": a.work / "B/full/standard",
                "D": base / "distributed",
                "S": base / "standard",
            }[m]
            np.testing.assert_array_equal(data, read(donor / f"hills/{h}"))
    np.testing.assert_array_equal(data[:, :2], KEYS)
    z = pd.DataFrame(
        data[:, 2:6], columns=["surface", "lateral", "tile", "base"], index=DATES
    )
    z["supply"] = z.sum(axis=1)
    z = z.loc["1982":]
    area = SITES["sum"].at[h]
    output = []
    for tag, q, n in [
        ("annual", z, 44),
        ("Apr-Jul", z[z.index.month.isin([4, 5, 6, 7])], 44),
        ("May19", z.loc[["2005-05-19"]], 1),
    ]:
        output.append(
            dict(
                hill=h,
                model=m,
                ratio=k,
                period=tag,
                **{key + "_mm": v * 1000 / area / n for key, v in q.sum().items()},
            )
        )
    print(h, k, m, flush=True)
    return output


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cal", type=Path)
    ap.add_argument("work", type=Path)
    ap.add_argument("forest", type=Path)
    ap.add_argument("--workers", type=int, default=5)
    a = ap.parse_args()
    jobs = [(h, k, m) for k in RATIOS for h in HILLS for m in "FDSB"]
    with ThreadPoolExecutor(a.workers) as pool:
        df = pd.DataFrame([r for rows in pool.map(run, jobs) for r in rows])
    df.to_csv(a.work / "panel.csv", index=False, float_format="%.12g")
