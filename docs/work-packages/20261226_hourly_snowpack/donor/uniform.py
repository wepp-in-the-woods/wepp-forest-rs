"""Run the unchanged and three diagnostic combinations on the previous slope."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from replay_panel import ARMS, replay, stage

if __name__ == "__main__":
    previous, work = (Path(x).resolve() for x in sys.argv[1:3])
    replay.binary = work / "model/target/release/wepp-forest-rs"
    items = []
    for n in [10, 4, 2, 1]:
        for m in "DS":
            ref = previous / "uniform" / f"{m}-same-{n}"
            for k in ["same", *ARMS]:
                home = work / "uniform" / f"{m}-{k}-{n}"
                stage(home, k)
                (home / "runs").symlink_to(ref / "runs", target_is_directory=True)
                items.append((home, 1, 0))
    with ThreadPoolExecutor(10) as pool:
        errors = list(pool.map(replay.launch, items))
    assert not any(errors)
    for home, _, _ in items:
        m, k, n = home.name.split("-")
        if k == "same" or (k == "wait" and n == "1"):
            path = Path("hills/1/H1.hbp")
            assert (home / path).read_bytes() == (
                previous / "uniform" / f"{m}-same-{n}" / path
            ).read_bytes()
