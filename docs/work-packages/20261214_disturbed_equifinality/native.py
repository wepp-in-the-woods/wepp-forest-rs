"""Full histories in isolated native working directories."""

import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

src, binary, out = (Path(p).resolve() for p in sys.argv[1:4])


def run(i):
    root = out / str(i)
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").mkdir()
    for f in [*src.glob("*.txt"), *src.glob(f"p{i}.*")]:
        if f.suffix in (".txt", ".cli", ".man", ".slp", ".sol"):
            (runs / f.name).symlink_to(f)
    deck = (src / f"p{i}.run").read_bytes().replace(b".hbp", b".pass.dat")
    log = subprocess.run(
        [binary],
        check=False,
        cwd=runs,
        input=deck,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        env={k: v for k, v in os.environ.items() if not k.startswith("WEPP_")},
    )
    (root / "log").write_bytes(log.stdout)
    if (
        log.returncode
        or b"COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" not in log.stdout
    ):
        print(i, log.returncode, log.stdout[-400:], flush=True)
        return False
    for ext in ("element", "pass"):
        shutil.move(root / f"output/H{i}.{ext}.dat", root / f"{ext}.dat")
    shutil.rmtree(root / "output")
    return True


ids = sorted(int(f.stem[1:]) for f in src.glob("p[0-9]*.run"))
with ThreadPoolExecutor(14) as pool:
    success = list(pool.map(run, ids))
print(sum(success), len(ids))
assert all(success)
