"""Manual paired replay. Each worker measures one executable at a time."""

import hashlib
import resource
import shutil
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "air"))

from measure import KEYS, SITES

ARMS = ["legacy", "zero", "pore"]
OUTPUTS = ["H195.hbp", "interchange/H.wat.parquet"]


def verify(root):
    for line in (HERE.parent / "air/climate.txt").read_text().splitlines():
        cols = line.split()
        if len(cols) == 3 and cols[0].isnumeric():
            site, label, digest = cols
            raw = (root / site / (label + ".cli.parquet")).read_bytes()
            assert hashlib.sha256(raw).hexdigest() == digest


def compare(a, b):
    for p in OUTPUTS:
        assert (a / p).read_bytes() == (b / p).read_bytes(), (a, b, p)


def cpu():
    z = resource.getrusage(resource.RUSAGE_CHILDREN)
    return z.ru_utime + z.ru_stime


def one(args):
    work, root, site, mode, case, index, audit = args
    key = f"{mode}-{case}"
    src = root / str(site)
    results = []
    for rep in range(1 if audit else 3):
        offset = (rep + index) % 3
        for treatment in (
            ["zero-audit", "pore-audit"] if audit else ARMS[offset:] + ARMS[:offset]
        ):
            arm = treatment.split("-")[0]
            d = work / str(site) / key / treatment
            if not rep:
                d.mkdir(parents=True)
                for name in [
                    "p195.man",
                    "p195.sol",
                    "p195.slp",
                    "gwcoeff.txt",
                    "pmetpara.txt",
                    case.split("-")[1] + ".cli.parquet",
                    key + ".toml",
                ]:
                    shutil.copyfile(src / name, d / name)
            out = "repeat" if rep else "out"
            with (d / f"run{rep}.log").open("w") as log:
                start_cpu = cpu()
                start = time.monotonic()
                subprocess.run(
                    [
                        work / treatment,
                        "hillslopes",
                        out,
                        key + ".toml",
                        "--threads",
                        "1",
                    ],
                    cwd=d,
                    check=True,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
                elapsed = time.monotonic() - start
                used = cpu() - start_cpu
            if audit or rep:
                compare(d / out, d.parent / arm / "out")
                shutil.rmtree(d / out)
            elif arm == "legacy":
                compare(d / out, src / key)
            results.append(
                {
                    "site": site,
                    "mode": mode,
                    "case": case,
                    "arm": arm,
                    "rep": rep + 1,
                    "cpu_s": used,
                    "wall_s": elapsed,
                }
            )
        print(site, key, rep + 1, "verified", flush=True)
    return results


if __name__ == "__main__":
    work, root = (Path(p).resolve() for p in sys.argv[1:3])
    audit = sys.argv[3:] == ["audit"]
    verify(root)
    assert all(
        (work / name).is_file()
        for name in (["zero-audit", "pore-audit"] if audit else ARMS)
    )
    jobs = [(site, m, k) for site in SITES.index for k in KEYS for m in "DS"]
    with ProcessPoolExecutor(8) as pool:
        rows = list(
            pool.map(one, [(work, root, *job, i, audit) for i, job in enumerate(jobs)])
        )
    if not audit:
        pd.DataFrame([item for group in rows for item in group]).to_csv(
            HERE / "timing.csv", index=False, float_format="%.6f"
        )
