"""Replay the two standard masks with passive logging on Blackwood 101."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from make import sub
from run import launch


def build(w):
    home = w / "trace"
    m = home / "model"
    shutil.copytree(w / "model", m, ignore=shutil.ignore_patterns("target"))
    p = m / "src/continuous/driver.rs"
    s = sub(
        p.read_text(),
        "blocked[i] = true;",
        'if Path::new("whole").exists() {blocked.fill(true)} else {blocked[i] = true;}',
    )
    s = sub(
        s,
        "            *actual=drainage.return_depths;",
        """            *actual=drainage.return_depths;
            if d.year==1997 && julian==2 {
                for h in 0..24 {
                    eprintln!("TRACE,{},{},{prior_length},{fin},{storm_volume},{},{},{},{},{}",index+1,h+1,
                        arriving[h]/area,guess[h],actual[h],partition.as_ref().unwrap().soil[h],partition.as_ref().unwrap().direct[h]);
                }
            }""",
    )
    s = sub(
        s,
        "            passes += 1;",
        """            passes += 1;
            if d.year==1997 && julian==2 {eprintln!("ITER,{passes},{}",blocked.iter().filter(|v|**v).count());}""",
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
    with ThreadPoolExecutor(2) as pool:
        codes = list(
            pool.map(
                lambda g: launch(home, g, "blackwood", 101, "S"), ["local", "localwide"]
            )
        )

        if any(codes):
            raise RuntimeError(codes)


if __name__ == "__main__":
    build(Path(sys.argv[1]).resolve())
