"""Independent instrumented checks of the field grid. Keep wave histories in scratch."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from histories import start

CASES = [
    ("cedar", 381),
    ("cedar", 681),
    ("blackwood", 101),
    ("blackwood", 181),
    ("blackwood", 561),
    ("blackwood", 161),
    ("cedar", 1),
]


def main(w):
    cases = CASES
    jobs = [
        (w, "fine", b, h, "D", arm) for b, h in cases for arm in ("candidate", "legacy")
    ]
    with ThreadPoolExecutor(14) as pool:
        list(pool.map(lambda job: start(*job), jobs))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
