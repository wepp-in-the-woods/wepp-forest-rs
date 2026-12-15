"""Stage the prior Bull Run flow fit and regenerate hourly passes using current Rust."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

here = Path(__file__).resolve().parent
work = Path(sys.argv[1]).resolve()
sys.path[:0] = [
    str(here.parent / name)
    for name in ["20261214_residue_validation", "20261214_sediment_calibration"]
]
import sediment
import trial

exe = here.parents[2] / "target/release/wepp-forest-rs"


def hills(root, workers):
    def one(i):
        with (root / f"output/H{i}.hbp").open("wb") as f:
            subprocess.run(
                [exe, "write-pass", root / f"runs/p{i}.run", str(i)],
                stdout=f,
                check=True,
            )

    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(one, range(1, 784)))


def route(root, workers):
    subprocess.run(
        [
            exe,
            "watershed",
            root / "runs/pw0.run",
            root / "routed",
            "--threads",
            str(workers),
        ],
        check=True,
    )


sediment.run.hills = sediment.run.route = lambda *_: None
sediment.replay(work, "14139800", "archive")
trial.run.hills, trial.run.route = hills, route
trial.simulate(work / "14139800_archive", work / "bull", "14139800", 1, 0.25, 160, 12)
