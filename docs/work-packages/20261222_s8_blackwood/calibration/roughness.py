"""Reroute the four S8 roughness variants from unchanged p120_t15 HBP files."""

import argparse
import hashlib
import shutil
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from score import DATES

TRIALS = ("0.040", "0.050", "0.060", "0.080", "0.100")
CONTROL = "p120_t15"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stage(base, work, n):
    # Keep the relative references and the run file itself unchanged.
    src, dest = base / "runs", work / "runs"
    dest.mkdir(parents=True)
    (work / "output").symlink_to((base / "output").resolve(), target_is_directory=True)
    for name in (
        "chan.inp",
        "gwcoeff.txt",
        "pmetpara.txt",
        "pw0.cli",
        "pw0.man",
        "pw0.sol",
        "pw0.str",
        "width.slp",
        "width.toml",
    ):
        shutil.copyfile(src / name, dest / name)
    rows = (src / "pw0.chn").read_bytes().splitlines(keepends=True)
    assert int(rows[1]) == 315 and len(rows) == 4 + 10 * 315
    for i in range(12, len(rows), 10):
        assert rows[i - 1].split()[1] == b"0.03" and rows[i].startswith(b"0.04 ")
        rows[i] = n.encode() + rows[i][4:]
    (dest / "pw0.chn").write_bytes(b"".join(rows))


def extract(work):
    path = work / "out"
    table = pq.ParquetFile(path / "interchange/ebe_pw0.parquet")
    data = table.read(
        columns=[
            "year",
            "julian",
            "element_id",
            "runoff_volume",
            "peak_runoff",
            "sediment_yield",
        ],
        use_threads=False,
    ).to_pandas()
    data = data[data.element_id == 916]
    assert np.array_equal(data.year, DATES.year) and np.array_equal(
        data.julian, DATES.day_of_year
    )
    daily = data[["runoff_volume", "peak_runoff", "sediment_yield"]].copy()
    daily.index = DATES
    daily.columns = ["volume_m3", "peak_m3_s", "export_kg"]
    assert np.isfinite(daily.values).all() and (daily.values >= 0).all()
    budget = np.genfromtxt(path / "sediment_budget.csv", names=True, delimiter=",")
    assert np.array_equal(budget["year"], DATES.year) and np.array_equal(
        budget["day"], DATES.day_of_year
    )
    np.testing.assert_array_equal(daily.export_kg, budget["outlet_kg"])
    return daily


def reroute(capture, n, workers):
    source = capture / "final"
    base = source / CONTROL
    model = source / "model"
    dest = capture / "final-roughness"
    key = "n" + n[-3:]
    work = dest / key
    print(time.ctime(), "start", key, flush=True)
    if n == TRIALS[0]:
        work = base
    else:
        stage(base, work, n)
        with (work / "route.log").open("w") as log:
            subprocess.run(
                [
                    model,
                    "watershed",
                    work / "runs/width.toml",
                    "out",
                    "--threads",
                    str(workers),
                    "--pass-memory-mib",
                    "4096",
                ],
                cwd=work,
                stdout=log,
                stderr=log,
                check=True,
            )
    daily = extract(work)
    daily.to_csv(dest / (key + ".csv"), index_label="date")
    print(time.ctime(), "verified", key, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--jobs", type=int, default=2)
    args = parser.parse_args()
    if not __debug__:
        parser.error("Run with assertions enabled")
    capture = args.capture.resolve()
    folder = capture / "final"
    assert sha(folder / "model") == (folder / "model.sha256").read_text().split()[0]
    assert len(list((folder / CONTROL / "output").glob("H*.hbp"))) == 601
    (capture / "final-roughness").mkdir(exist_ok=True)
    reroute(capture, TRIALS[0], args.workers)
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda n: reroute(capture, n, args.workers), TRIALS[1:]))
