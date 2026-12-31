"""Isolate a subnormal Wave-1 mass diagnostic failure in the scratch replay."""

import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "d6"))
from build import sub
from panel import digest

w = Path(sys.argv[1]).resolve()
trial = w / "underflow"
shutil.copytree(w / "candidate", trial / "candidate")
(trial / "decks").symlink_to(w / "decks")
m = trial / "candidate/model"
f = m / "src/continuous/erosion/timed/distributed.rs"
s = sub(
    f.read_text(),
    "            if !error.is_finite() || error > nu / (1. - nu) * (supply + spent) {",
    """            let relative=nu/(1.-nu)*(supply+spent);
            // Absolute subnormal rounding in kg or kg/m converted back to kg.
            let absolute=nu/(1.-nu)*f64::MIN_POSITIVE*plane.fwidth.max(1.);
            if error > relative && error <= relative+absolute {
                eprintln!("SUBNORMAL,{start},{supply:e},{spent:e},{absolute:e}");
            }
            if !error.is_finite() || error > relative + absolute {""",
)
f.write_text(s)
with (m.parent / "build.log").open("w") as out:
    subprocess.run(
        ["cargo", "build", "--offline", "--locked", "--release", "-j", "6"],
        cwd=m,
        check=True,
        stderr=out,
        stdout=out,
    )
print(digest(f), digest(m / "target/release/wepp-forest-rs"))
