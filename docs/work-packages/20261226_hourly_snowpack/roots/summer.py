"""Extend the old hourly trace window in a separate instrumented build."""

import subprocess
import sys
from pathlib import Path
from shutil import copytree, ignore_patterns

prior, work = (Path(x).resolve() for x in sys.argv[1:])
model = work / "summer-model"
copytree(prior / "model", model, ignore=ignore_patterns("target"))
driver = model / "src/continuous/driver.rs"
source = driver.read_text()
key = "(1994,299..=300)"
assert source.count(key) == 1
driver.write_text(source.replace(key, "(1994,182..=334)"))
subprocess.run(
    ["cargo", "build", "--locked", "--release", "-j", "8"], cwd=model, check=True
)
for arm in ["prepared", "source"]:
    ref = work / "cedar" / f"D-{arm}"
    home = work / "summer" / arm
    home.mkdir(parents=True)
    for item in ("runs", "inflow", "study-arm"):
        (home / item).symlink_to(ref / item)
    with (home / "err").open("x") as err:
        subprocess.run(
            [
                model / "target/release/wepp-forest-rs",
                "hillslopes",
                home / "hill",
                home / "runs/p1.run.toml",
                "--threads",
                "1",
            ],
            cwd=home,
            stdout=subprocess.DEVNULL,
            stderr=err,
            check=True,
        )
    assert (ref / "hills/1/H1.hbp").read_bytes() == (home / "hill/H1.hbp").read_bytes()
