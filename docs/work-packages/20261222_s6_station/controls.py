"""Repeat the S4 comparative trial with the station reduction and its shadow."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from station import base, counts, couple, stations


def patch(src):
    couple.ledger.patch(src)
    counts(src)
    stations(
        src.parents[1] / "third_party/openwepp/erosion/erosion_continuity.rs", True
    )


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Enable assertions")
    root = Path(sys.argv[1]).resolve()
    base.PIN = couple.ledger.PIN
    base.patch = patch
    base.build(root)
    with ThreadPoolExecutor(5) as pool:
        assert all(pool.map(lambda i: base.run(root, i), base.IDS))
