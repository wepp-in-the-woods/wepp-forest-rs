"""Audit channel transfers on the verified passes in an isolated build."""

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_confluence"))
from probe import build

PIN = "553fc40e7f35599fcc0ec1cb004ed4b60a1e8766"

if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    binary = build(root, pin=PIN, check=HERE / "check.rs", count=21)
    runs = root / "runs"
    # Add the intermediate reaches to the report list only.
    (runs / "all.inp").write_text(
        "1 600\n0\n21\n" + " ".join(map(str, range(54, 75))) + "\n"
    )
    ws = runs / "all.toml"
    ws.write_text((runs / "ws8.toml").read_text().replace('"chan.inp"', '"all.inp"'))
    with (root / "observed.log").open("xb") as log:
        subprocess.run(
            [binary, "watershed", ws, root / "observed", "--threads", "8"],
            stderr=log,
            check=True,
        )
