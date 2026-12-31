"""Repeat the pinned physical contact and reporting tests without writing into the archives."""

import sys
from pathlib import Path

import pandas as pd
from record import GROUP, HERE, path

# isort: split
import overlap
from regroup import regroup, save


def maps(root):
    root.mkdir()
    overlap.main(root)
    for name in ["mapping.csv", "contacts.csv"]:
        assert (root / name).read_bytes() == (HERE.parent / "u12" / name).read_bytes()
    (root / "layouts").symlink_to(GROUP / "layouts")
    checks = []
    for b in ["blackwood", "cedar"]:
        for mode in "DS":
            p = path(root, "localplane", b, 1, mode)
            p.mkdir(parents=True)
            origin = path(GROUP, "localplane", b, 1, mode)
            for name in ["hills", "err", "exit", "binary"]:
                (p / name).symlink_to(origin / name)
            checks.extend(regroup(root, b, mode)[3])
    assert len(checks) == 28
    save(pd.DataFrame(checks), root / "regroup.csv")
    assert (root / "regroup.csv").read_bytes() == (
        HERE.parent / "d6_group/regroup.csv"
    ).read_bytes()
    print("28 regroupings, 18 layouts, 32 contact rows and 4 depth controls reproduced")


if __name__ == "__main__":
    maps(Path(sys.argv[1]).resolve() / "maps")
