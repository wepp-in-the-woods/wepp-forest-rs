"""Regenerate the 692970c0 Cedar frost-on hillslope tables in scratch."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

base, work = [Path(p).resolve() for p in sys.argv[1:3]]
exe = work / "old/target/release/wepp-forest-rs"


def run(i):
    out = work / "historical" / str(i)
    out.parent.mkdir(exist_ok=True)
    name = f"H{i}.hbp"
    if not (out / name).exists():
        with (out.parent / f"{i}.log").open("w") as log:
            subprocess.run(
                [
                    exe,
                    "hillslopes",
                    out,
                    "--write-pass",
                    "--forest-sources",
                    str(i),
                    f"p{i}.run",
                ],
                cwd=base / "runs",
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
    assert (out / name).read_bytes() == (base / "output" / name).read_bytes(), i


if __name__ == "__main__":
    with ThreadPoolExecutor(int(sys.argv[3])) as pool:
        for i, _ in enumerate(pool.map(run, range(1, 865)), 1):
            if i % 100 == 0 or i == 864:
                print(i, flush=True)
