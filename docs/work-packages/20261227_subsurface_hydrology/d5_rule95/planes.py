"""Fill only the 4 and 1 m soil gaps in D2 at fixed 1 m surface strips."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run import D1, HILLS, ROOT, digest


def replay(task):
    basin, n, rule = task
    source = (
        ROOT
        / ("forest-surface.FgN3yv" if n == 20 else "forest-et-grid.dGvfXQ")
        / basin
        / f"D-room-{n}"
    )
    path = work / "planes" / basin / str(n) / rule
    path.mkdir(parents=True)
    for name in ("trial", "inflow", "study-arm", "runs"):
        p = source / name
        if p.is_dir():
            shutil.copytree(p, path / name)
        else:
            shutil.copy2(p, path / name)
    binary = D1.parent / "d2" / f"{rule}-1/model/target/release/wepp-forest-rs"
    assert f"{digest(binary)}  {binary.relative_to(D1.parent / 'd2')}" in manifest
    with (path / "1.log").open("x") as log, (path / "1.err").open("x") as err:
        subprocess.run(
            [
                "/usr/bin/time",
                "-f",
                "cost %e %U %S %M",
                binary,
                "hillslopes",
                path / "hills/1",
                path / "runs/p1.run.toml",
                "--threads",
                "1",
            ],
            cwd=path,
            stdout=log,
            stderr=err,
            check=True,
        )
    print(*task, flush=True)


if __name__ == "__main__":
    work = Path(sys.argv[1]).resolve()
    manifest = Path(
        "docs/work-packages/20261227_subsurface_hydrology/d2/binaries.sha256"
    ).read_text()
    jobs = [
        (basin, n, rule)
        for basin in HILLS
        for n in (80, 20)
        for rule in ("power", "donor", "receiver")
    ]
    with ThreadPoolExecutor(12) as pool:
        list(pool.map(replay, jobs))
