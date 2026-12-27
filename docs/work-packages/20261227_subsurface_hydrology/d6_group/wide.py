"""Whole-day cascade comparison on the three Blackwood profiles with repeated returns."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from make import sub
from run import FIELDS, launch

w = Path(sys.argv[1]).resolve()
m = w / "wide/model"
shutil.copytree(w / "model", m, ignore=shutil.ignore_patterns("target"))
p = m / "src/continuous/driver.rs"
p.write_text(sub(p.read_text(), "blocked[i] = true;", "blocked.fill(true);"))
with (w / "wide/build.log").open("xb") as f:
    subprocess.run(
        ["cargo", "build", "--offline", "--locked", "--release", "-j", "12"],
        cwd=m,
        stdout=f,
        stderr=f,
        check=True,
    )
with ThreadPoolExecutor(3) as pool:
    codes = list(pool.map(lambda t: launch(w / "wide", "local", *t, "S"), FIELDS[2:]))
    if any(codes):
        raise RuntimeError(codes)
