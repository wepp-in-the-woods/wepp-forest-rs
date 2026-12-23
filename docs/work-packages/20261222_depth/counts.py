"""Manual follow-up with the original ponding observer on the two long challenges."""

import csv
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "20261222_profile"))
from scores import REFERENCE, products, read
from timing import run


def census(root, idx):
    dest = root / str(idx)
    if not dest.exists():
        result = run(root, dest, idx, "distributed", True)
        assert result[-1], idx
    assert products(dest) == {
        r["path"]: r["sha256"]
        for r in read(REFERENCE / "products.csv")
        if int(r["id"]) == idx
    }
    refs = [r for r in read(REFERENCE / "steps.csv") if int(r["id"]) == idx]
    (cells,) = {int(r["cells"]) for r in refs}
    step = f"STEP {cells}\n"
    steps = calls = repeats = bisections = avoided = 0
    with (dest / "log").open() as log:
        for line in log:
            if line == step:
                steps += 1
            elif line.startswith("SOLVE "):
                _, _, _, iterations, n, _, previous, _ = line.split()
                n, previous, iterations = int(n), int(previous), int(iterations)
                assert 0 <= previous <= n
                calls += n
                repeats += previous
                bisections += iterations * n
                avoided += iterations * previous
    assert steps == sum(int(r["steps"]) for r in refs)
    return [idx, steps, steps * cells, calls, repeats, bisections, avoided]


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    with (root / "counts.csv").open("w") as f:
        out = csv.writer(f, lineterminator="\n")
        out.writerow(
            ["id", "steps", "visits", "solves", "previous", "bisections", "avoided"]
        )
        for idx in (485, 1143):
            out.writerow(census(root, idx))
