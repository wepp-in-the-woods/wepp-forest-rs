"""Reuse N5's sparse snow and outlet observers with no numerical changes."""

import subprocess
import sys
from pathlib import Path
from cases import N5

w = Path(sys.argv[1]).resolve()
for name, rev in [("trace", "6097e7f5"), ("old", "dc39d2d6")]:
    root = w / name
    script = (
        (N5 / "instrument.py")
        .read_text()
        .replace("69ba651b", rev)
        .replace('"examples",', '"examples", "docs/run-files", "tests/fixtures",')
    )
    if not root.exists():
        (w / f"{name}.py").write_text(script)
        subprocess.run([sys.executable, "-B", w / f"{name}.py", root], check=True)
    exe = root / "target/release/wepp-forest-rs"
    import shutil

    if name == "trace" and not (w / "hills").exists():
        shutil.copy2(exe, w / "hills")
    if name == "old":
        shutil.copy2(exe, w / "prev")
    # Apply only the ten-date MC4 outlet observer. Do not import the erosion experiment.
    pre = script[script.index("def before") : script.index('before("winter.rs"')]
    diag = (N5 / "diagnostic.py").read_text()
    exec(
        "import csv\nfrom datetime import datetime\n"
        + pre
        + diag[diag.index('with (here / "blocks.csv")') :],
        dict(root=root, here=N5, subprocess=subprocess),
    )
    shutil.copy2(exe, w / ("route" if name == "trace" else "prior_route"))
