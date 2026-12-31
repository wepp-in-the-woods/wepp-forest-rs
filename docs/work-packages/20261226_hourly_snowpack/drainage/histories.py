"""Paired histories. Change only scratch soil drainage at fixed Kcb."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "roots"))
from extract import MAPS
from panel import launch

ARMS = ["local", "open", "joint", "power", "room"]
LEVEL = {"cedar": 80, "blackwood": 95}


def cases():
    for b, level in LEVEL.items():
        hills = sorted(MAPS.loc[MAPS.basin == b, "hill"].unique())
        for m in "DS":
            for arm in ARMS:
                yield b, level, m, arm, hills


def main(archive, work, workers, only=None):
    binary = work / "model/target/release/wepp-forest-rs"
    jobs = []
    for b, level, m, arm, hills in cases():
        if only and arm != only:
            continue
        prior = archive / b / f"{m}-source-{level}"
        home = work / b / f"{m}-{arm}"
        home.mkdir(parents=True, exist_ok=True)
        for name in ["runs", "inflow", "study-arm"]:
            link = home / name
            if link.is_symlink():
                assert link.samefile(prior / name)
            else:
                link.symlink_to(prior / name)
        (home / "trial").write_text(arm + "\n")
        for h in hills:
            with (prior / f"{h}.err").open("rb") as f:
                f.seek(-300, 2)
                cost = float(f.readlines()[-1].split()[1])
            jobs.append((cost, binary, home, h, None))
    assert len(jobs) == 150 * (1 if only else len(ARMS))
    with ThreadPoolExecutor(workers) as pool:
        list(pool.map(launch, sorted(jobs, reverse=True)))


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:3]), int(sys.argv[3]), *sys.argv[4:])
