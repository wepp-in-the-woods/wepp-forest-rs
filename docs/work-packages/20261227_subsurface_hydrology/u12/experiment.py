"""Build a private D6 timing instrument. No production options or changes."""

import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pin import FIELDS, GROUP, HERE, deck, sub
from run import launch

PROFILES = [("cedar", 1), ("blackwood", 1), *FIELDS]


def build(w):
    m = w / "model"
    shutil.copytree(GROUP / "model", m, ignore=shutil.ignore_patterns("target"))
    src = m / "src/continuous"
    with (src / "hourly.rs").open("a") as f:
        f.write("\n" + (HERE / "supply.rs").read_text())
    p = src / "driver.rs"
    code = sub(
        p.read_text(),
        "            let prior_length = if !distributed",
        """            let schedule = melt_event.then(||hourly::local_winter(melt_rates,f64::from(throughfall)));
            let prior_length = if !distributed""",
    )
    code = sub(
        code,
        "                } else if prior_length > 0. {\n                    // DISAG fits",
        """                } else if let Some(local) = schedule {
                    connect(local,duration,hourly::Clock::Melt(&transfer.melt_volume))
                } else if prior_length > 0. {
                    // DISAG fits""",
    )
    # Retain inherited standard handling of rain and of negative daily FIN.
    p.write_text(code)
    p = src / "scheduled.rs"
    code = sub(
        p.read_text(),
        "            let (rows,mut storm,mut q)=(rows,storm,q);",
        """            if melt_event {
                let source=hourly::local_winter(melt_rates,net.into());
                assert_eq!(source.rain,wave_day.partition.rain,"local winter supply {} {julian} {}",d.year,index+1);
            }
            let (rows,mut storm,mut q)=(rows,storm,q);""",
    )
    p.write_text(code)
    compile_model(m)


def compile_model(m):
    with (m.parent / "build.log").open("wb") as f:
        subprocess.run(
            ["cargo", "build", "--release", "--offline", "--locked", "-j", "16"],
            cwd=m,
            stdout=f,
            stderr=f,
            check=True,
        )


def histories(w):
    def run(job):
        b, h, m = job
        return launch(w, "localplane" if h == 1 else "local", b, h, m, deck(b, h, m))

    with ThreadPoolExecutor(14) as pool:
        codes = list(pool.map(run, [(b, h, m) for b, h in PROFILES for m in "SD"]))
        if any(codes):
            raise RuntimeError(codes)


if __name__ == "__main__":
    out = Path(sys.argv[1]).resolve()
    build(out)
    histories(out)
