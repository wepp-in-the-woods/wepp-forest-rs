"""Reproduce the Cedar Kcb sensitivity stop on a single untruncated hillslope."""

import hashlib
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from replay import hashes

root = Path(sys.argv[1]).resolve()
src = root / "runs/cedar/new-ref/runs"
env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_")}
for value in [0.99, 1.0, 1.01, 1.05, 1.1]:
    with TemporaryDirectory() as folder:
        dest = Path(folder)
        for p in [*src.glob("p298.*"), *src.glob("*.txt")]:
            if p.name == "pmetpara.txt":
                assert p.read_text().count(",1.1,") == 5
                (dest / p.name).write_text(p.read_text().replace(",1.1,", f",{value},"))
            else:
                (dest / p.name).symlink_to(p)
        for version in ["old", "new"]:
            exe = root / version
            assert hashlib.sha256(exe.read_bytes()).hexdigest() == hashes[version]
            result = subprocess.run(
                [exe, "write-pass", "p298.run.toml", "298", "--forest-sources"],
                cwd=dest,
                env=env,
                capture_output=True,
                check=False,
            )
            if value == 1.0 and version == "new":
                assert (
                    result.returncode == 1
                    and b"erosion.wave1.ktrato" in result.stderr
                    and b"OFE 3, 1990 day 330" in result.stderr
                )
                print(version, value, result.stderr.decode().strip())
            else:
                result.check_returncode()
                if value == 1.1:
                    assert (
                        result.stdout
                        == (
                            root / f"runs/cedar/{version}-ref/output/H298.hbp"
                        ).read_bytes()
                    )
                print(version, value, len(result.stdout))
