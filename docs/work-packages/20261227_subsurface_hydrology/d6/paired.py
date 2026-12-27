import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from histories import start
from refined import CASES


def run(w):
    pairs = [
        (w, "fine", b, h, "S", arm, 8, "standard" if arm == "candidate" else "legacy")
        for b, h in CASES
        for arm in ("candidate", "legacy")
    ]
    pairs += [(w, "clock", "blackwood", h, "D", "candidate", 16) for h in (561, 161)]
    pairs += [(w, "repeat", "cedar", 381, "D", arm) for arm in ("candidate", "legacy")]
    with ThreadPoolExecutor(10) as pool:
        list(pool.map(lambda job: start(*job), pairs))


if __name__ == "__main__":
    run(Path(sys.argv[1]))
