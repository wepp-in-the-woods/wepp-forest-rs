"""Use the existing instrumented control replay on a specified model revision."""

import runpy
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

controls = Path(__file__).resolve().parent.parent / "20261222_controls"
sys.path.insert(0, str(controls))
from controls import TIME, series

prior, root = (Path(arg).resolve() for arg in sys.argv[1:3])
build = runpy.run_path(str(TIME / "replay.py"))["build"]
probe = build(root, 1, pin=sys.argv[3])
with ThreadPoolExecutor(2) as pool:
    clean = pool.submit(series, prior, root, "clean", root / "model")
    series(prior, root, "probe", probe)
    clean.result()
