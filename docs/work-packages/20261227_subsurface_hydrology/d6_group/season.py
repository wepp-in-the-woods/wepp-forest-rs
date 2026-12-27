"""Test the local hourly schedule across the same five standard histories."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from make import sub
from run import FIELDS, launch


def build(w):
    home = w / "season"
    m = home / "model"
    shutil.copytree(w / "model", m, ignore=shutil.ignore_patterns("target"))
    p = m / "src/continuous/driver.rs"
    s = sub(
        p.read_text(),
        "                let split = if let Some(day) = timed_day {",
        """                let split = if melt_event && direct==0. && transfer.storm_volume==0. && fin>=0. {
                    hourly::Partition::melt(&hourly,fin)
                } else if let Some(day) = timed_day {""",
    )
    p.write_text(s)
    with (home / "build.log").open("xb") as f:
        subprocess.run(
            ["cargo", "build", "--release", "--locked", "--offline", "-j", "12"],
            cwd=m,
            stdout=f,
            stderr=f,
            check=True,
        )
    with ThreadPoolExecutor(5) as pool:
        codes = list(pool.map(lambda t: launch(home, "local", *t, "S"), FIELDS))
        if any(codes):
            raise RuntimeError(codes)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
