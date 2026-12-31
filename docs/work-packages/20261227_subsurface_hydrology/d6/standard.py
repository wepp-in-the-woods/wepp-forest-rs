"""Account for rounding to a REAL subnormal at a diagnostic handoff."""

import shutil
import subprocess
import sys
from pathlib import Path

from build import sub
from panel import digest


def rebuild(w):
    dest = w / "standard"
    shutil.copytree(w / "candidate", dest)
    m = dest / "model"
    f = m / "src/continuous/driver.rs"
    s = sub(
        f.read_text(),
        "assert!(\n                (input - applied).abs() <= bound,",
        """// Absolute rounding at half a least subnormal per converted depth.
            let underflow = 0.5 * f64::from(Depth::from_bits(1)) * f64::from(self.area) * amounts.len() as f64;
            assert!(
                (input - applied).abs() <= bound + underflow,""",
    )
    f.write_text(s)
    with (dest / "build.log").open("w") as file:
        subprocess.run(
            ["cargo", "build", "--locked", "--offline", "--release", "-j", "6"],
            cwd=m,
            stdout=file,
            stderr=file,
            check=True,
        )
    print(digest(m / "target/release/wepp-forest-rs"))


if __name__ == "__main__":
    rebuild(Path(sys.argv[1]))
