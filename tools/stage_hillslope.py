"""Verify the vendored hillslopes or copy one complete input set into fresh scratch."""
import argparse
import csv
from hashlib import sha256
from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[1] / "diagnostics/hillslopes"


def inputs(directory):
    """WEPPcloud stores many numbered decks alongside project-wide sidecars."""
    shared = []
    hills = {}
    for path in sorted(directory.iterdir()):
        if not path.is_file() or path.is_symlink():
            raise ValueError(f"expected a regular input file: {path}")
        match = re.match(r"^(p[0-9]+|pw0)\.", path.name)
        if directory.is_relative_to(ROOT / "cloud") and match:
            hills.setdefault(match[1], []).append(path)
        else:
            shared.append(path)
    return shared, hills


def digest(paths):
    # Same format as tools/replay_local.py, including empty files and final newline.
    manifest = "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in sorted(paths))
    return sha256(manifest.encode()).hexdigest()


def verify(paths, row):
    if digest(paths) != row["sha256"]:
        raise ValueError(f"input manifest mismatch: {row['run']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", nargs="?", help="run column from inventory.csv (omit to check all)")
    parser.add_argument("destination", nargs="?", type=Path, help="new case directory")
    args = parser.parse_args()
    if bool(args.run) != bool(args.destination):
        parser.error("supply both run and destination, or neither")
    with (ROOT / "inventory.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    decks = {row["run"]: row for row in rows}
    if len(decks) != len(rows):
        raise ValueError("duplicate run in inventory")
    if args.run:
        if args.run not in decks:
            parser.error(f"unknown hillslope {args.run!r}")
        row = decks[args.run]
        deck = ROOT / args.run
        shared, hills = inputs(deck.parent)
        paths = shared + hills.get(deck.stem, [])
        verify(paths, row)
        runs = args.destination / "runs"
        args.destination.mkdir(parents=True)
        runs.mkdir()
        (args.destination / "output").mkdir()
        for path in paths:
            shutil.copyfile(path, runs / path.name)
        verify(runs.iterdir(), row)
        print(runs / deck.name)
        return

    actual = {str(p.relative_to(ROOT)) for p in ROOT.rglob("p[0-9]*.run")}
    if actual != decks.keys():
        raise ValueError(f"unlisted or missing controls: {sorted(actual ^ decks.keys())}")
    for directory in sorted({(ROOT / name).parent for name in decks}):
        shared, hills = inputs(directory)
        for deck in directory.glob("p[0-9]*.run"):
            row = decks[str(deck.relative_to(ROOT))]
            verify(shared + hills.get(deck.stem, []), row)
    with (ROOT / "networks.csv").open(newline="") as stream:
        for row in csv.DictReader(stream):
            verify((ROOT / row["run"]).parent.iterdir(), row)
    print(f"Verified {len(decks)} hillslope input sets and their network inputs.")


if __name__ == "__main__":
    main()
