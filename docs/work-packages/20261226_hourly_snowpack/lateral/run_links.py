"""Replay all incoming links against byte-checked partial-depth controls."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "storage"))
import replay
from replay import IDS


def stage(home, arm):
    home.mkdir(parents=True)
    (home / "study-arm").write_text("partial")
    (home / "inflow").write_text(arm)


def run(archive, prior, work, workers):
    replay.binary = work / "model/target/release/wepp-forest-rs"
    tasks = []
    cases = []
    for b, ids in IDS.items():
        for mode in "DS":
            prefix = prior / "daily" / b
            for ref in ("archive", "active"):
                dest = work / "daily" / b / f"{mode}-{ref}"
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.symlink_to(prefix / dest.name, target_is_directory=True)
            audit = pd.read_csv(prefix / f"{mode}-partial/audit.csv").set_index("hill")
            for arm in ["top", "same"]:
                home = work / b / f"{mode}-{arm}"
                stage(home, arm)
                (home / "runs").symlink_to(
                    prior / b / f"{mode}-partial/runs", target_is_directory=True
                )
                tasks.extend((home, i, audit.loc[i, "cpu_s"]) for i in ids)
                cases.append((archive, work, b, mode, arm))
    tasks.sort(key=lambda j: -j[2])
    with ThreadPoolExecutor(workers) as pool:
        errors = list(pool.map(replay.launch, tasks))
    print(len(tasks), sum(bool(f) for f in errors), flush=True)
    assert not any(errors)
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(replay.collect, cases))
    for _, _, b, m, arm in cases:
        current = pd.read_csv(work / "daily" / b / f"{m}-{arm}/audit.csv")
        old = pd.read_csv(prior / "daily" / b / f"{m}-partial/audit.csv")
        identical = current.pass_sha256 == old.pass_sha256
        assert (identical | ((old.ofes > 1) & (arm == "same"))).all()
        print(b, m, arm, "identical", identical.sum(), "single", sum(old.ofes == 1))


if __name__ == "__main__":
    run(*(Path(x).resolve() for x in sys.argv[1:4]), int(sys.argv[4]))
