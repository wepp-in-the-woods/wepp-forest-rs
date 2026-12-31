"""Expose the hourly water path at Cedar hill 1 and require the same HBP passes."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "recharge"))
from trace import parse


def build(arm):
    root = work / ("layers-" + arm)
    # The profile observer has the identical N5 source and different prints.
    shutil.copytree(profile, root, ignore=shutil.ignore_patterns("target", ".git"))
    shutil.copy2(
        work / arm / "src/continuous/frost.rs", root / "src/continuous/frost.rs"
    )
    subprocess.run(
        ["cargo", "build", "--locked", "--release", "-j", "15"], cwd=root, check=True
    )


def replay(job):
    mode, arm = job
    case = (
        archive / "cedar" / (mode + "-both")
        if arm == "active"
        else work / "cedar" / (mode + "-" + arm)
    )
    binary = (
        profile
        if arm == "active"
        else work / ("layers-" + ("raw" if arm == "source" else arm))
    )
    folder = work / "focus" / (mode + "-" + arm)
    folder.mkdir(parents=True)
    with (folder / "1.csv").open("w") as f:
        subprocess.run(
            [
                binary / "target/release/wepp-forest-rs",
                "hillslopes",
                folder / "hill",
                case / "runs/p1.run.toml",
                "--threads",
                "1",
            ],
            stdout=f,
            stderr=subprocess.DEVNULL,
            check=True,
        )
    assert (folder / "hill/H1.hbp").read_bytes() == (
        case / "hills/1/H1.hbp"
    ).read_bytes()
    result = []
    for record, _, _ in parse(folder / "1.csv"):
        result.append(dict(mode=mode, arm=arm, **record))
    assert len(result) == 2
    return result


if __name__ == "__main__":
    archive, work, profile, out = (Path(p).resolve() for p in sys.argv[1:5])
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(build, ["raw", "no_rain"]))
        jobs = [
            (m, a) for m in ["D", "S"] for a in ["active", "no_rain", "raw", "source"]
        ]
        rows = [r for pair in pool.map(replay, jobs) for r in pair]
    pd.DataFrame(rows).to_csv(out / "hill1.csv", index=False, float_format="%.10g")
