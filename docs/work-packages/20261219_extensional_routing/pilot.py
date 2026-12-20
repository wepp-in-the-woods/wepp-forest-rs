"""Stage the full extensional-deepness network with its first year of forcing."""

import argparse
import re
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("wepp", type=Path, help="the production wepp directory")
    parser.add_argument("scratch", type=Path, help="a new private directory")
    parser.add_argument("released_binary", type=Path)
    args = parser.parse_args()
    source = args.wepp.resolve() / "runs"
    binary = args.released_binary.resolve(strict=True)
    args.scratch.mkdir()
    runs = args.scratch.resolve() / "runs"
    runs.mkdir()
    for path in source.iterdir():
        target = runs / path.name
        if path.name.endswith(".run.toml"):
            deck, changes = re.subn(r"(?m)^years = 46$", "years = 1", path.read_text())
            if changes != 1:
                raise ValueError(f"expected the original 46-year control in {path}")
            target.write_text(deck)
        else:
            target.symlink_to(path)
    decks = sorted(p.name for p in runs.glob("p[0-9]*.run.toml"))
    subprocess.run(
        [binary, "hillslopes", "../output", *decks, "--threads", "16"],
        cwd=runs,
        check=True,
    )


if __name__ == "__main__":
    main()
