"""Single diagnostic history per challenge, as in the Stage 2A protocol."""

import csv
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "20261222_profile"))
from scores import REFERENCE, products, read
from timing import run

root = Path(sys.argv[1]).resolve()
(cpu,) = os.sched_getaffinity(0)
refs = read(REFERENCE / "products.csv")
with (root / "challenge.csv").open("x") as f:
    out = csv.writer(f, lineterminator="\n")
    out.writerow(
        ["id", "cpu", "sha256", "wall_s", "cpu_s", "rss_kib", "exit", "complete"]
    )
    for idx in (1143, 485, 459):
        dest = root / "challenge" / str(idx)
        result = run(root, dest, idx, "distributed", True)
        out.writerow([idx, cpu, *result])
        f.flush()
        print(idx, result, flush=True)
        if not result[-1] or products(dest) != {
            r["path"]: r["sha256"] for r in refs if int(r["id"]) == idx
        }:
            raise SystemExit(f"Failed comparison on {idx}")
