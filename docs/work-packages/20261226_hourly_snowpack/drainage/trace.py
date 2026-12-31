"""Verify Kcb histories against experimental hourly contact observer passes."""

import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "roots"))
from panel import launch


def trace(observer, archive, work, workers):
    binary = observer / "model/target/release/wepp-forest-rs"
    jobs = []
    with (HERE.parent / "kcb/audit.csv").open() as f:
        audit = list(csv.DictReader(f))
    for basin, level in [("cedar", 80), ("blackwood", 95)]:
        for mode in "DS":
            src = archive / basin / f"{mode}-source-{level}"
            assert all(
                float(s.split(",")[1]) == level / 100
                for s in (src / "runs/pmetpara.txt").read_text().splitlines()[1:]
            )
            home = work / basin / mode
            home.mkdir(parents=True)
            for name in ["runs", "study-arm", "inflow"]:
                (home / name).symlink_to(src / name)
            for row in audit:
                if (row["basin"], row["mode"], row["soil"], float(row["kcb"])) != (
                    basin,
                    mode,
                    "source",
                    level / 100,
                ):
                    continue
                h = int(row["hill"])
                ref = src / f"hills/{h}/H{h}.hbp"
                jobs.append((int(row["ofes"]), binary, home, h, ref))
    assert len(jobs) == 150
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(launch, sorted(jobs, reverse=True)))


if __name__ == "__main__":
    trace(*(Path(x).resolve() for x in sys.argv[1:4]), int(sys.argv[4]))
