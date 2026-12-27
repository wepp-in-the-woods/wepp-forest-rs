"""Prepare the pinned observer and apply a diagnostic-only soil calculation."""

import runpy
import subprocess
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
root = Path(sys.argv[1]).resolve()
runpy.run_path(str(here.parent / "n5/instrument.py"))
subprocess.run(["git", "apply", str(here / "profile.patch")], cwd=root, check=True)
subprocess.run(
    ["cargo", "build", "--release", "--locked", "-j", "24"], cwd=root, check=True
)
