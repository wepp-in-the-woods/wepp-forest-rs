"""Exercise the R11 stop and save the first outputs beside the unchanged input decks."""

import shutil
from concurrent.futures import ThreadPoolExecutor

from paired import exe, launch, x

assert __debug__ and exe.name != "retry"
jobs = [(a, i) for i in [149, 580, 720, 741] for a in ("C", "E")]
for a, i in jobs:
    d = x / a / str(i)
    assert all(
        not (d / name).exists() for name in ["output", "ok", "time", "pass.hbp", "log"]
    )
with ThreadPoolExecutor(max_workers=6) as pool:
    codes = list(pool.map(launch, jobs))
for (a, i), code in zip(jobs, codes, strict=True):
    assert bool(code) == (i == 741)
    d = x / a / str(i)
    dest = x / "failure" / a / str(i)
    dest.mkdir(parents=True)
    for name in ["output", "ok", "time", "pass.hbp", "log"]:
        if (d / name).exists() or (d / name).is_symlink():
            shutil.move(d / name, dest / name)
