"""Run one pair of sediment histories with the R2 flow driver per distinct input."""

import concurrent.futures
import shutil
import sys
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
R2 = HERE.parent / "r2"
sys.path.append(str(R2))
from run import job, sha


def ids():
    t = pd.read_csv(R2 / "results/cases.csv")
    costs = pd.read_csv(R2 / "results/cost.csv").set_index(["arm", "hill"])
    for r in t[t.arm.isin(["D0", "D1"])].itertuples():
        if r.arm == "D1" and r.role in ["diagnostic", "control"]:
            continue
        ref = "B" if r.role == "control" else r.arm
        yield costs.loc[(ref, r.hill), "cpu_s"], r, ref


def run(geo, work, n):
    assert (HERE / "results/decisions.csv").exists()
    if not (work / "mixed").exists():
        (work / "mixed").symlink_to(geo / "mixed", target_is_directory=True)
    manifest = {
        s[66:]: s[:64]
        for s in (R2.parent / "r1/results/history.sha256").read_text().splitlines()
    }
    for p in (geo / "mixed").iterdir():
        if p.suffix != ".sol":
            assert sha(p) == manifest["gw8/full/Map/hills/" + p.name]
    with concurrent.futures.ThreadPoolExecutor(max_workers=n) as pool:
        pending = []
        for _, r, _ in sorted(ids(), key=lambda x: -x[0]):
            p = work / r.arm / str(r.hill)
            p.mkdir(parents=True, exist_ok=True)
            f = geo / r.arm / str(r.hill) / "fractions"
            assert sha(f) == r.fraction_sha
            assert sha(geo / "mixed" / f"p{r.hill}.sol") == r.soil_sha
            if (p / "ok").exists():
                assert (p / "ok").read_text() == sha(work / "solver")
                continue
            shutil.copy(f, p)
            pending.append(pool.submit(job, work, r.arm, r.hill))
        assert not sum(f.result() for f in pending)


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), int(sys.argv[3]))
