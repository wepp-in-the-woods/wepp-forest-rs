"""Linux-only, opt-in publication checks using private copies of the small run."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time


def run(binary, src, replace):
    with tempfile.TemporaryDirectory() as work:
        root = Path(work)
        target = root / "interchange"
        target.mkdir()
        for name in (
            "H.reporting.json", "interchange_version.json", "H.wat.parquet", "H.pass.parquet",
            "H.element.parquet", "H.soil.parquet", "H.wat.annual.parquet",
        ):
            shutil.copyfile(src / name, target / name)
        annual = target / "H.wat.annual.parquet"
        old = annual.stat()
        # Exercise the stable-identity path without a timing assertion in CI.
        while int(time.time()) <= int(old.st_ctime):
            time.sleep(0.05)
        argv = [binary, "totalwatsed3", root, "--progress-json"]
        with subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            for line in proc.stdout:
                event = json.loads(line)
                if event["event"] == "aggregate":
                    # On the 100-year case the remaining progress fills the
                    # bounded pipe before publication even if this reader stalls.
                    if replace:
                        replacement = root / "new"
                        shutil.copy2(annual, replacement)
                        replacement.replace(annual)
                    else:
                        with annual.open("r+b") as writer:
                            writer.write(b"X")
                        os.utime(annual, ns=(old.st_atime_ns, old.st_mtime_ns))
                    break
            _, err = proc.communicate(timeout=60)
            if not proc.returncode or b"reporting source changed" not in err:
                raise RuntimeError(f"expected in-flight change rejection, got {err!r}")
        summary = target / "totalwatsed3.parquet"
        if summary.exists() or list(root.glob(".interchange-*")):
            raise RuntimeError("published or abandoned output from failed attempt")
        shutil.copyfile(src / annual.name, annual)
        subprocess.run(argv[:-1], check=True)
        if summary.read_bytes() != (src.parent / "base0.parquet").read_bytes():
            raise RuntimeError("retry disagrees with parent")
        print("Rejected replacement" if replace else "Rejected rewrite with restored mtime",
              "and verified retry against parent")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("interchange", type=Path)
    options = parser.parse_args()
    for replace in (False, True):
        run(options.binary.resolve(), options.interchange, replace)
