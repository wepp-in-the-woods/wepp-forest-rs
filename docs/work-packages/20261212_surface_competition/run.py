"""Run the pinned recycling controls, then add a test-only soil competitor."""
import os
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
prior = here.parent / "20261212_surface_recycling"
forest, work = [Path(s).resolve() for s in sys.argv[1:]]
subprocess.run([sys.executable, prior/"run.py", forest, work], check=True)
subprocess.run([sys.executable, prior/"check.py", work], check=True)
for name in ("scores.csv", "history.csv"):
    assert (work/name).read_bytes() == (prior/name).read_bytes()
with (work/"rust/src/continuous/wq/surface.rs").open("a") as stream:
    stream.write('\n#[cfg(test)] mod competition { use super::*; include!(env!("COMPETITION")); }\n')
env = dict(os.environ, CARGO_TARGET_DIR=str(work/"target"), COMPETITION=str(here/"competition.rs"),
           RESULTS=str(work), SOIL_ACCESS="1", LAG="0", PRIORITY="0",
           INPUT=(here.parent/"20261212_surface_establishment/observations.csv").read_text())
subprocess.run(["cargo", "test", "--lib", "--locked", "surface::competition"], cwd=work/"rust",
               env=env, check=True)
