"""Rotate assignments for full-history confirmation on selected decks."""

import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from run_speed import paired

CHECKS = [
    ("blackwood", 581),
    ("blackwood", 41),
    ("blackwood", 501),
    ("blackwood", 101),
    ("cedar", 381),
]
ARMS = ["base", "resume", "fast"]


def check(root):
    # Keep the original physical cores for each triplet and rotate the
    # assignments twice. Serialize any groups sharing the same cores.
    groups = {}
    for b, h in CHECKS:
        cpu = int((root / "panel0" / b / str(h) / "D/base/core").read_text())
        groups.setdefault(cpu // 3, []).append((cpu % 3, (b, h)))

    def worker(group):
        for offset, key in groups[group]:
            for n in [1, 2]:
                paired(root, f"confirm{n}", key, ARMS, 3 * group, False, offset + n)

    with ThreadPoolExecutor(len(groups)) as pool:
        list(pool.map(worker, groups))


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
