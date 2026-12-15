"""Exercise the direct WEPPpy Parquet path and compare the passes byte for byte."""

import filecmp
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from replay import ENV, HILLS, RUST, SCENARIOS


def check(root):
    folder = root / "direct"
    shutil.copytree(root / "runs", folder / "runs")
    args = [s for i in HILLS for s in (str(i), f"runs/p{i}.run")]
    subprocess.run(
        [RUST, "hillslopes", "output", "--write-pass", "--forest-sources", *args],
        cwd=folder,
        env=ENV,
        check=True,
    )
    for i in HILLS:
        path = f"output/H{i}.hbp"
        assert filecmp.cmp(folder / path, root / "rust" / path, shallow=False)
    subprocess.run(
        [
            RUST,
            "watershed",
            "runs/pw0.run",
            "output",
            "--threads",
            "8",
            "--forest-sources",
            "--parquet",
        ],
        cwd=folder,
        env=ENV,
        check=True,
    )
    verify(root)


def verify(root):
    folder = root / "direct"
    files = sorted((folder / "output/interchange").glob("*.parquet"))
    rows = {f.name: pq.ParquetFile(f).metadata.num_rows for f in files}
    assert len(rows) == 20 and min(rows.values()) > 0, rows
    assert rows["chanwb.parquet"] == 16437 and rows["chnwb.parquet"] == 61 * 16437
    assert rows["H.wat.parquet"] == len(HILLS) * 16437
    event = pd.read_parquet(folder / "output/interchange/ebe_pw0.parquet")
    csv = pd.read_csv(
        root / "rust/routed/water_events.csv", float_precision="round_trip"
    )
    for column, text, dtype in [
        ("year", "year", int),
        ("julian", "day", int),
        ("element_id", "element", int),
        ("runoff_volume", "volume_m3", np.float32),
        ("peak_runoff", "peak_m3_s", np.float32),
        ("sediment_yield", "outlet_sediment_kg", np.float64),
    ]:
        assert np.array_equal(event[column], csv[text].astype(dtype)), column
    print(root.name, rows, flush=True)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(check, [work / name for name in SCENARIOS]))
