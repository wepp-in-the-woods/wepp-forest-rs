"""Execute a new 24-year Cedar run with the published frost-on parameters."""

import sys
from pathlib import Path

pkg = Path(__file__).resolve().parent.parent / "20261214_cedar_calibration"
sys.path.insert(0, str(pkg))
import run
from frost import states

work = Path(sys.argv[1]).resolve()
mode = sys.argv[2]
root = work / f"cedar_{mode}"
run.RUST = states.RUST = work / mode
run.stage(work / "source", root, 1, 0.12, 0, 1.1, 0.25)
run.hills(root, 20)
run.route(root, 8)
states.summarize(root, root / "states.csv", 10)
