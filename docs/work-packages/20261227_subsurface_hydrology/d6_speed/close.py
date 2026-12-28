"""Cross over each case where the compact D6 driver took longer in the panel."""

import sys
from pathlib import Path

from repeat import ARMS
from run_speed import paired

CLOSE = [("blackwood", 441), ("cedar", 321), ("cedar", 601)]
if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    for b, h in CLOSE:
        for i in [1, 2]:
            paired(root, f"cross{i}", (b, h), ARMS, 18, False, i)
