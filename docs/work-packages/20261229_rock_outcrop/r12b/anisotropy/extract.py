"""Recover all 8,766 days and use the Cedar depth study's accepted water checks and observations."""

import os
import sys
from hashlib import sha256
from pathlib import Path

import pandas as pd

root = Path(os.environ["STUDY"])
x = Path(os.environ["X"])
control = Path(os.environ["CONTROL"])
sys.path.insert(0, str(control))
import pairs as c
from hill_data import aggregate


def raw(name):
    return (control if x.name == "10_1" else x) / name


def match(name):
    assert (control / name).read_bytes() == (x / name).read_bytes(), name


assert x.parent.resolve() == root.resolve()
if x.name == "10_1":
    wd = x / "network/C"
    wd.mkdir(exist_ok=True, parents=True)
    for nm in ("routed", "runs", "done", "stderr"):
        if not (wd / nm).exists():
            (wd / nm).symlink_to(control / "network/C" / nm)
if sys.argv[1] == "hills":
    r = pd.read_csv(raw("C.csv"))
    assert sorted(r.hill) == list(range(1, 865))
    for row in r.itertuples():
        assert sha256(raw(f"C/{row.hill}/pass.hbp").read_bytes()).hexdigest() == row.hbp
    aggregate(raw(""), "T")
    match("T-profiles.csv")
    if x.name == "10_1":
        match("T-hills.csv.gz")
else:
    assert (x / "network/C/done").exists()
    assert (x / "T-hills.csv.gz").exists()
    z = c.inspect()
    series = c.series(z, "T")
    score, ev = c.stats(series, "T")
    c.save(pd.DataFrame([score]), "fit")
    series.to_csv(
        x / "T-daily.csv.gz",
        index_label="date",
        float_format="%.12g",
        compression={"method": "gzip", "mtime": 0},
    )
    if x.name == "10_1":
        for f in (
            "audit.csv",
            "T-floods.csv",
            "T-daily.csv.gz",
            "T-low.csv",
            "T-monthly.csv",
            "T-windows.csv",
            "T-annual.csv",
        ):
            match(f)
    print(x.name, score)
    (x / "verified").touch()
