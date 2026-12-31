"""Replay the R13 release cases into a new scratch tree."""

import os
import tomllib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import histories as h

assert __debug__
z = Path(os.environ["Z"])
original = h.x
h.x = z / "recheck"
h.observer = h.exe
h.exe = Path("target/release/wepp-forest-rs").resolve()


def replay(job):
    case, i = job
    a = case.removeprefix("new-")
    src = original / a / str(i)
    dest = h.x / case / str(i)
    dest.mkdir(parents=True)
    text = (src / "run.toml").read_text()
    (dest / "run.toml").write_text(text)
    for name in tomllib.loads(text)["inputs"].values():
        if isinstance(name, str):
            base = src
            if name == "site.cli.parquet":
                base = z / "regenerated" / f"{i}-{a[2:]}"
                assert h.sha(base / name) == h.sha(src / name)
            (dest / name).symlink_to(base / name)
    rc = h.run(job)
    assert rc == 0, job
    assert h.sha(dest / "pass.hbp") == h.sha(src / "pass.hbp"), job


jobs = [
    (f"A-Daymet-{mode}", i) for i in (549, 581, 591) for mode in ("daily", "hourly")
]
jobs += [(case, i) for case in ("C", "new-C") for i in (333, 581)]
jobs += [("new-A", 333)]
with ThreadPoolExecutor(len(jobs)) as pool:
    list(pool.map(replay, jobs))
