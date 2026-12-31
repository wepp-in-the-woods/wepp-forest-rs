"""Cross donor apportionment and the link clock on full hillslope histories."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "lateral"))
from run_links import IDS, replay, stage

ARMS = ["share", "wait", "both"]


def run(archive, previous, work, workers):
    replay.binary = work / "model/target/release/wepp-forest-rs"
    assert b"unexpected experiment" in replay.binary.read_bytes()
    jobs = []
    cases = []
    for b, ids in IDS.items():
        for m in "DS":
            for k in ["archive", "active", "same"]:
                dest = work / "daily" / b / f"{m}-{k}"
                dest.parent.mkdir(exist_ok=True, parents=True)
                dest.symlink_to(
                    previous / "daily" / b / dest.name, target_is_directory=True
                )
            audit = pd.read_csv(work / "daily" / b / f"{m}-same/audit.csv").set_index(
                "hill"
            )
            for k in ARMS:
                home = work / b / f"{m}-{k}"
                stage(home, k)
                (home / "runs").symlink_to(
                    previous / b / f"{m}-same/runs", target_is_directory=True
                )
                jobs.extend((home, i, audit.loc[i, "cpu_s"]) for i in ids)
                cases.append((archive, work, b, m, k))
    jobs.sort(key=lambda x: -x[2])
    with ThreadPoolExecutor(workers) as pool:
        failures = list(pool.map(replay.launch, jobs))
    print(len(jobs), sum(bool(f) for f in failures), flush=True)
    assert not any(failures)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(replay.collect, cases))
    for _, _, b, m, k in cases:
        prefix = work / "daily" / b
        x = pd.read_csv(prefix / f"{m}-{k}/audit.csv")
        ref = pd.read_csv(prefix / f"{m}-same/audit.csv")
        assert x.hill.equals(ref.hill)
        if k == "wait":
            assert (x.pass_sha256.eq(ref.pass_sha256) | (x.ofes > 1)).all()


if __name__ == "__main__":
    run(*[Path(s).resolve() for s in sys.argv[1:4]], int(sys.argv[4]))
