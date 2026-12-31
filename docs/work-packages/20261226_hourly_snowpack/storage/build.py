"""Isolate the final-depth increment in a scratch N5 observer build."""

import runpy
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1]).resolve()
runpy.run_path(str(Path(__file__).resolve().parents[1] / "n5/instrument.py"))
file = root / "src/continuous/soil.rs"
s = file.read_text()
expr = "*last_depth += (200. - sum).max(0.) + 200.;"
assert s.count(expr) == 1
file.write_text(s.replace(expr, "*last_depth += (200. - sum).max(0.);"))
subprocess.run(
    ["cargo", "build", "--release", "--locked", "-j", "24"], cwd=root, check=True
)
