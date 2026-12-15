"""Read all independently generated passes using the original network."""

import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

sys.path.insert(
    0, str(Path(__file__).resolve().parents[1] / "20261214_cedar_calibration")
)
from run import ENV, HILLS, RUST


def extract(root):
    assert all((root / f"output/H{i}.hbp").stat().st_size for i in HILLS)
    with TemporaryDirectory(dir=root) as tmp:
        run = Path(tmp)
        for name in ("pw0.run", "pw0.str"):
            shutil.copyfile(root / "runs" / name, run / name)
        with (root / "boundary.csv").open("wb") as out:
            subprocess.run(
                [RUST, "pass-boundary", run / "pw0.run", "--forest-sources"],
                env=ENV,
                stdout=out,
                check=True,
            )


if __name__ == "__main__":
    extract(Path(sys.argv[1]).resolve())
