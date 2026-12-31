"""Replay the U4 comparison against D6 without writing into either archive."""

import sys
from pathlib import Path

from runs import LIVE, PROFILES, U4
from verify_live import path, tables


def view(folder, source):
    folder.mkdir(parents=True, exist_ok=True)
    for name in ["err", "exit", "binary", "hills", "runs", "fixed-window"]:
        out = folder / name
        if (source / name).exists() and not out.exists():
            out.symlink_to(source / name)


def prior(root):
    work = root / "recheck"
    work.mkdir(exist_ok=True)
    if not (work / "model").exists():
        (work / "model").symlink_to(LIVE / "model")
    for clock in ["original", "fixed"]:
        for b, h in PROFILES:
            for case in (
                ["localpanel", "localrepeat"]
                if (b, h) == ("blackwood", 101)
                else ["localpanel"]
            ):
                view(
                    path(work / clock, case, b, h, "D"),
                    path(LIVE / clock, case, b, h, "D"),
                )
    tables(work, [("panel", b, h) for b, h in PROFILES])
    for new in (work / "tables").glob("*.csv"):
        old = (U4 / new.name).read_bytes().splitlines()
        relevant = [
            line
            for i, line in enumerate(old)
            if not i or line.startswith(b"panel,") or new.name == "storm.csv"
        ]
        assert new.read_bytes().splitlines() == relevant, new
        print(new.name, len(relevant) - 1, "rows reproduced")


if __name__ == "__main__":
    prior(Path(sys.argv[1]).resolve())
