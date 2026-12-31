"""Extend the matched event trace to November. Test prior switch exposure."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from flood_replay import BIN, BINS, HILLS, digest, identities, path, run


def compile_history(w, a):
    out = w / "autumn" / a
    shutil.copytree(w / a / "model", out / "model")
    target = (
        out
        / "model/src/continuous"
        / ("driver.rs" if a == "legacy" else "scheduled.rs")
    )
    s = target.read_text()
    assert s.count("(1996,336..=366)") == 2
    s = s.replace("(1996,336..=366)", "(1996,306..=366)")
    if a == "legacy":
        old = 'day_index==6210 && std::path::Path::new("bypass95").exists()'
        assert s.count(old) == 1
        s = s.replace(old, 'std::path::Path::new("power").exists()')
    target.write_text(s)
    with (out / "build.log").open("xb") as log:
        subprocess.run(
            ["cargo", "build", "--offline", "--locked", "--release", "-j", "8"],
            cwd=out / "model",
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    (out / "binary").write_text(digest(out / BIN) + "\n")


def main(w):
    with ThreadPoolExecutor(6) as pool:
        list(pool.map(lambda a: compile_history(w, a), BINS))
        jobs = [
            pool.submit(run, w, g, h, a, w / "autumn" / a / BIN)
            for h in HILLS
            for g, a in [("nov", "legacy"), ("nov", "candidate"), ("power", "legacy")]
        ]
        for job in jobs:
            job.result()
    for h in HILLS:
        for a in BINS:
            assert identities(path(w, "nov", h, a)) == identities(
                path(w, "source", h, a)
            )


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve())
