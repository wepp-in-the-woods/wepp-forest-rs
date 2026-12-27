"""Repeat the Room histories with only the distributed wave target changed."""

import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "roots"))
from panel import launch

# Cedar's three large November contributors and the three largest January
# surface depths among the Blackwood distributed Room sample.
HILLS = {"cedar": (341, 601, 421), "blackwood": (421, 501, 581)}


def link(src, dst):
    dst.mkdir(parents=True)
    for name in ("inflow", "study-arm", "trial", "runs"):
        (dst / name).symlink_to(src / name)


def main(planes, fine, field, work):
    binary = work / "model/target/release/wepp-forest-rs"
    jobs = []
    for b, hills in HILLS.items():
        dst = work / "field" / b / "D-room"
        link(field / b / "D-room", dst)
        jobs.extend((0, binary, dst, h, None) for h in hills)
        for mode, n in [("D", 40), ("D", 20), ("S", 40), ("D", 80)]:
            if n == 80 and b == "cedar":
                continue
            key = f"{mode}-room-{n}"
            src = (fine if n == 80 else planes) / b / key
            home = work / b / key
            link(src, home)
            reference = src / "hills/1/H1.hbp" if mode == "S" or n == 80 else None
            jobs.append((0, binary, home, 1, reference))
    with ThreadPoolExecutor(len(jobs)) as pool:
        for task in as_completed([pool.submit(launch, job) for job in jobs]):
            task.result()


if __name__ == "__main__":
    main(*(Path(x).resolve() for x in sys.argv[1:]))
