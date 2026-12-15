"""Run the release binary on each staged complete history."""

import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

root, exe = (Path(p).resolve() for p in sys.argv[1:3])


def run(deck):
    folder = deck.parent.parent
    with (folder / "after.csv").open("wb") as dst:
        r = subprocess.run(
            [exe, "run", deck.name],
            cwd=deck.parent,
            stdout=dst,
            stderr=subprocess.PIPE,
            check=False,
        )
    print(folder.name, r.returncode, r.stderr.decode().strip(), flush=True)
    return r.returncode == 0


with ThreadPoolExecutor(12) as pool:
    decks = [
        next(p.parent.glob("runs/p*.run")) for p in sorted(root.glob("*/inputs.sha256"))
    ]
    assert len(decks) == 23
    assert all(list(pool.map(run, decks)))
