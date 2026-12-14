"""Check native hills individually, or route a complete set of Rust passes."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run import ENV, HILLS, stage


def execute(root, bin_dir, hill=None):
    name = f"p{hill}" if hill else "pw0"
    kind = "HILLSLOPE" if hill else "WATERSHED"
    binary = bin_dir / ("wepp_hill" if hill else "wepp")
    deck = root / f"runs/{name}.run"
    log = root / (f"{name}.log" if hill else "native.log")
    with deck.open("rb") as f, log.open("wb") as out:
        p = subprocess.run(
            [binary],
            cwd=deck.parent,
            env=ENV,
            stdin=f,
            stdout=out,
            stderr=subprocess.STDOUT,
            check=False,
        )
    completion = log.read_text(errors="replace")
    if p.returncode or f"{kind} SIMULATION SUCCESSFULLY" not in completion:
        print("STOP", name, flush=True)
        return name
    return None


if __name__ == "__main__":
    _, mode, work, name, *params = sys.argv
    work = Path(work).resolve()
    root = work / name
    if mode == "route":
        assert not (root / "native.log").exists()
        assert all((root / f"output/H{i}.hbp").stat().st_size for i in HILLS)
        if execute(root, work / "bin"):
            raise ValueError("Forest routing stopped")
    else:
        assert mode == "hills"
        src, n, k, *settings = params
        stage(Path(src), root, 1, float(k), 0.0, *map(float, settings))
        with ThreadPoolExecutor(int(n)) as pool:
            failures = []
            for i, failed in enumerate(
                pool.map(lambda h: execute(root, work / "bin", h), HILLS), 1
            ):
                if failed:
                    failures.append(failed)
                if i % 100 == 0:
                    print(i, flush=True)
        print("Excluded from the boundary comparison", failures)
        if failures != ["p296"]:
            raise ValueError("Review changed native completion list")
