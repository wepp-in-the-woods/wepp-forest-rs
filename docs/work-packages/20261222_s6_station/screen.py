"""One full history per challenge to screen scratch builds. Exclude from scores."""

import csv
import os
import sys
from pathlib import Path

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / "20261222_s5_coupled"))
from consumers import products, read, timing

if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = Path(sys.argv[1])
    (cpu,) = os.sched_getaffinity(0)
    refs = read(here.parent / "20261222_s5_coupled/products.csv")
    with (root / "screen.csv").open("x") as stream:
        w = csv.writer(stream, lineterminator="\n")
        w.writerow(
            [
                "variant",
                "id",
                "cpu",
                "sha256",
                "wall_s",
                "cpu_s",
                "rss_kib",
                "exit",
                "complete",
            ]
        )
        for i in [485, 1143]:
            dest = root / "check" / str(i)
            result = timing.run(root, dest, i, "distributed", True)
            w.writerow([root.name, i, cpu, *result])
            stream.flush()
            print(root.name, i, result, flush=True)
            assert result[-1] and products(dest) == {
                r["path"]: r["sha256"] for r in refs if int(r["id"]) == i
            }
