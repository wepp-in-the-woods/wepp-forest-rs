"""Replay only the two source hills and require archival identity."""

import csv
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d6"))
from layers import reduce_one
from panel import digest
from results import load

ARCHIVE = Path("/workdir/scratch/forest-d6.jbgPoGgb")
BINS = {
    "legacy": "497aba548e1d1426cf4396a256151659dbc7a3069ebeeb0d53eddd233946c677",
    "candidate": "1e7320da5b97fbbea6543cfa544e0b967e8f108e4b7f5d280ede862dcddd697d",
}
HILLS = (101, 561)
BIN = "model/target/release/wepp-forest-rs"


def path(w, g, h, a, mode="D"):
    return w / g / "blackwood" / str(h) / mode / a


def identities(base):
    return {
        str(p.relative_to(base)): digest(p)
        for p in (base / "hills").rglob("*")
        if p.is_file()
    }


def verify():
    with (HERE.parent / "d6/records.csv").open() as s:
        rows = [
            r
            for r in csv.DictReader(s)
            if r["basin"] == "blackwood"
            and int(r["hill"]) in HILLS
            and r["grid"] == "source"
        ]
    assert len(rows) == 8
    for r in rows:
        h = int(r["hill"])
        case = path(ARCHIVE, "source", h, r["arm"], r["mode"])
        folder = case / "hills" / str(h)
        for name, filename in [
            ("wat", "interchange/H.wat.parquet"),
            ("pass", "interchange/H.pass.parquet"),
            ("hbp", f"H{h}.hbp"),
        ]:
            assert digest(folder / filename) == r[name]
    for a, sha in BINS.items():
        assert digest(ARCHIVE / a / BIN) == sha


def run(w, g, h, a, exe, stocks=None):
    dest = path(w, g, h, a)
    source = path(ARCHIVE, "source", h, a)
    dest.mkdir(parents=True)
    (dest / "runs").symlink_to((source / "runs").resolve())
    for marker in ["trial", "inflow", "study-arm", "sync"]:
        (dest / marker).write_bytes((source / marker).read_bytes())
    (dest / "layers").touch()
    if g == "bypass":
        (dest / "bypass95").touch()
    if g == "power":
        (dest / "power").touch()
    if stocks is not None:
        (dest / "stocks").write_text(stocks)
    (dest / "binary").write_text(digest(exe) + "\n")
    with (dest / "err").open("xb") as log:
        rc = subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                exe,
                "hillslopes",
                dest / "hills" / str(h),
                dest / "runs" / f"p{h}.run.toml",
                "--threads",
                "1",
            ],
            cwd=dest,
            stdout=subprocess.DEVNULL,
            stderr=log,
            check=False,
        ).returncode
    (dest / "exit").write_text(str(rc) + "\n")
    assert rc == 0, dest
    if g in ["source", "self"]:
        assert len(identities(dest)) == 11 and identities(dest) == identities(source), (
            dest
        )
    load(dest)
    print(g, h, a, reduce_one(dest)[1], flush=True)


if __name__ == "__main__":
    verify()
    w = Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(4) as pool:
        cases = [
            pool.submit(run, w, "source", h, a, ARCHIVE / a / BIN)
            for h in HILLS
            for a in BINS
        ]
        for job in cases:
            job.result()
