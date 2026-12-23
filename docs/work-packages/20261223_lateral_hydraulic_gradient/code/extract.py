"""Compact local copy of the two May 19 archive controls for offline analysis."""

from pathlib import Path
import pandas as pd, hashlib

src = Path("/home/workdir/blackwood-s7-11-wJBQjzfU/rerun/calibration/lateral")
for name, digest, cols in [
    (
        "hourly",
        "d694920d0c4f056c3556490f003e0ec6290ee3964a461847b99205408e240530",
        "hill model ofe hour input lat ret deep mask lateral_out_m3",
    ),
    (
        "ofe",
        "a49a8a59976e4a4454f13cb0d4f8b624110777ad70a701bb425569e3788e9aef",
        "hill model ofe toe lat_m3",
    ),
]:
    f = src / (name + ".csv")
    assert hashlib.sha256(f.read_bytes()).hexdigest() == digest
    d = pd.read_csv(f, usecols=cols.split(), dtype=str)
    d[d.model.isin(["S", "D"])].to_csv(
        Path("raw") / (name + ".csv.gz"),
        index=False,
        compression={"method": "gzip", "mtime": 0},
    )
