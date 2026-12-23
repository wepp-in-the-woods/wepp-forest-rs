"""Double actual counts around the 32-strip control, independent of slope."""

import concurrent.futures
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "20261221_hydrology_architecture")
)
from bench import execute

root = Path(sys.argv[1]).resolve()
mode = sys.argv[2]


def run(args):
    i, n = args
    name = f"{mode}-n{n}"
    result = execute(root, root / "hist" / str(i) / name, i, name)
    print(i, name, *result, flush=True)
    assert result[-1]


with concurrent.futures.ThreadPoolExecutor(6) as pool:
    list(
        pool.map(
            run,
            [
                (i, n)
                for n in (64, 16, 8)
                for i in (1143, 1617, 1660, 925, 485)
                if (i, n) != (485, 64)
            ],
        )
    )
