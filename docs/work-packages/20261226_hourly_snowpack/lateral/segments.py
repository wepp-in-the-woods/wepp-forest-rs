"""Uniform 80 m hillslope with replicated Cedar hill 1 soil and management."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run_links import replay, stage


def prepare(work, mode, n, arm):
    home = work / "uniform" / f"{mode}-{arm}-{n}"
    stage(home, arm)
    src = work / "cedar" / f"{mode}-top/runs"
    dst = home / "runs"
    dst.mkdir()
    for filename in [
        "p1.run.toml",
        "p1.cli",
        "pmetpara.txt",
        "gwcoeff.txt",
        "frost.txt",
    ]:
        (dst / filename).symlink_to(src / filename)
    (dst / "p1.slp").write_text(
        f"97.5\n{n}\n193.9857 160.0\n" + (f"2 {80 / n}\n0.0, 0.20 1.0, 0.20\n" * n)
    )
    sol = (src / "p1.sol").read_text()
    prefix, body = sol.split("Any comments:\n1 1\n")
    (dst / "p1.sol").write_text(prefix + f"Any comments:\n{n} 1\n" + body * n)
    man = (src / "p1.man").read_text()
    man = man.replace("1 # number of ofes", f"{n} # number of ofes")
    man = man.replace("used for each OFE\n  1\n", "used for each OFE\n" + "  1\n" * n)
    intro, rows = man.split("24 # number of years in a single rotation\n")
    assert len(rows.strip().splitlines()) == 48
    lines = rows.splitlines()
    man = intro + "24 # number of years in a single rotation\n"
    for j in range(24):
        man += ("\n".join(lines[2 * j : 2 * j + 2]) + "\n") * n
    (dst / "p1.man").write_text(man)
    return home, 1, 0


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    replay.binary = work / "model/target/release/wepp-forest-rs"
    jobs = [
        prepare(work, m, n, k)
        for n in [10, 4, 2, 1]
        for m in "DS"
        for k in ["top", "same"]
    ]
    with ThreadPoolExecutor(12) as pool:
        results = list(pool.map(replay.launch, jobs))
    assert not any(results)
