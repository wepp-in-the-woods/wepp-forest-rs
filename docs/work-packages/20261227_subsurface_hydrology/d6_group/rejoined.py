"""Replay the corrected four-group hills in both modes."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run import ARCH, launch


def run(w, b, h, m):
    path = w / "terrain" / b / str(h) / "4"
    dest = path / ("restored" + m)
    dest.mkdir()
    for f in (ARCH / "decks" / b / str(h) / m).iterdir():
        (dest / f.name).symlink_to(
            path / "fixed" / f.name if f.suffix in [".man", ".slp", ".sol"] else f
        )
    return launch(w, "localjoined", b, h, m, dest)


if __name__ == "__main__":
    w = Path(sys.argv[1]).resolve()
    with ThreadPoolExecutor(4) as pool:
        codes = list(
            pool.map(
                lambda t: run(w, *t),
                [
                    (b, h, m)
                    for b, h in [("blackwood", 101), ("cedar", 681)]
                    for m in "DS"
                ],
            )
        )
        if any(codes):
            raise RuntimeError(codes)
