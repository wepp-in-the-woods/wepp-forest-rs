"""Single-deck diagnostic using the frozen distributed history and reports."""

import csv
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_profile"))
from scores import REFERENCE, products, read
from timing import run

ROOT = Path(sys.argv[1]).resolve()
EXPECTED = {
    r["path"]: r["sha256"] for r in read(REFERENCE / "products.csv") if r["id"] == "1"
}


def execute(build, rep):
    mode = build if build in ("native", "standard") else "distributed"
    binary = ROOT / (build if mode == "distributed" else "base")
    dest = ROOT / "runs" / str(rep) / build
    result = run(binary, dest, 1, mode, True)
    assert result[-1], dest
    if mode == "distributed":
        assert products(dest) == EXPECTED, dest
    elif mode == "standard":
        assert products(dest) == products(ROOT / "runs" / "0" / "standard")
    else:
        (deck,) = (dest / "runs").glob("*.run")
        assert (
            deck.parent / deck.read_text().splitlines()[5].strip()
        ).stat().st_size > 0
    print(rep, build, result, flush=True)
    return result


if __name__ == "__main__":
    if sys.argv[2] in ("count", "shadow"):
        execute(sys.argv[2], "observe")
    else:
        assert sys.argv[2] == "pairs"
        (cpu,) = os.sched_getaffinity(0)
        modes = ("native", "base", "last", "standard")
        with (ROOT / "timing.csv").open("x") as stream:
            out = csv.writer(stream, lineterminator="\n")
            out.writerow(
                [
                    "rep",
                    "order",
                    "build",
                    "cpu",
                    "sha256",
                    "wall_s",
                    "cpu_s",
                    "rss_kib",
                    "exit",
                    "complete",
                ]
            )
            for rep in range(5):
                for order, build in enumerate(modes if rep % 2 else reversed(modes)):
                    out.writerow([rep, order, build, cpu, *execute(build, rep)])
                    stream.flush()
