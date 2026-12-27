"""January 2 only. Hold local melt timing fixed independently of the mask."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from make import sub
from run import launch


def build(w):
    home = w / "clock"
    m = home / "model"
    shutil.copytree(w / "trace/model", m, ignore=shutil.ignore_patterns("target"))
    p = m / "src/continuous/driver.rs"
    s = sub(
        p.read_text(),
        "        let mut blocked = vec![false; n];",
        """        let mut blocked = vec![false; n];
        if d.year==1997 && julian==2 {
            if Path::new("localtwo").exists() { blocked[15..17].fill(true); }
            if Path::new("localall").exists() { blocked.fill(true); }
        }""",
    )
    s = sub(
        s,
        "                let split = if let Some(day) = timed_day {",
        """                let split = if d.year==1997 && julian==2 {
                    assert!(melt_event && direct==0. && transfer.storm_volume==0. && fin>=0.);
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
    with ThreadPoolExecutor(3) as pool:
        codes = list(
            pool.map(
                lambda g: launch(home, g, "blackwood", 101, "S"),
                ["local", "localtwo", "localall"],
            )
        )
        if any(codes):
            raise RuntimeError(codes)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
