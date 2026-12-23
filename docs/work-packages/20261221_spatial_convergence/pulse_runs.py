"""Matched day-one traces for peaks on receiving reaches."""

import concurrent.futures
import sys
from pathlib import Path

sys.path.insert(
    0, str(Path(__file__).resolve().parent.parent / "20261221_hydrology_architecture")
)
from bench import execute

root = Path(sys.argv[1]).resolve()


def run(args):
    i, suffix = args
    name = "pulse" + suffix
    result = execute(root, root / "hist" / str(i) / name, i, name)
    print(i, name, *result, flush=True)
    assert result[-1]


with concurrent.futures.ThreadPoolExecutor(9) as pool:
    list(
        pool.map(
            run,
            [
                (i, suffix)
                for suffix in ("", "-2", "-n16", "-profile", "-n8", "-n64")
                for i in (1143, 1617, 1660, 485, 925)
                if (i not in (485, 1143) or suffix in ("", "-2", "-n16"))
            ]
            + [(1641, suffix) for suffix in ("", "-2", "-profile")],
        )
    )
