"""Scratch N5 builds differing only in the thawed storm conductivity expression."""

import runpy
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
arm = sys.argv[2]
assert arm in ("no_rain", "raw")
# Reuse the N5 snow observer without changing its output or production source.
sys.argv = [str(Path(__file__).resolve().parents[1] / "n5/instrument.py"), str(root)]
runpy.run_path(sys.argv[0])
file = root / "src/continuous/frost.rs"
s = file.read_text()
expr = "adjusted_conductivity(avks, sealing, cover, warm_precip, crop_factor)"
assert s.count(expr) == 1
replacement = expr.replace("warm_precip", "0.") if arm == "no_rain" else "avks"
file.write_text(s.replace(expr, replacement))
subprocess.run(
    ["cargo", "build", "--release", "--locked", "-j", "12"], cwd=root, check=True
)
