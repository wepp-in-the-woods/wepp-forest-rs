"""Read-only D6 input inventory. Run from the repository root, redirect stdout to scratch."""

import csv
import hashlib
import sys
import tomllib
from collections import defaultdict
from decimal import Decimal
from pathlib import Path

HERE = Path(__file__).resolve().parent
PANEL = HERE.parents[1] / "20261226_hourly_snowpack/contacts/prepared.csv"
ARCHIVE = Path("/workdir/scratch/forest-drainage.OxzfJB/extra")
MANIFEST = Path("/workdir/scratch/forest-subsurface.pMVG3G/files.sha256")


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def read_deck(root, hill, distributed, hashes):
    path = root / f"p{hill}.run.toml"
    assert digest(path) == hashes[str(path)], path
    deck = tomllib.loads(path.read_text())
    assert deck.pop("distributed_hydrology", False) is distributed
    assert deck["hillslope_id"] == hill and deck["water_balance"] == "hourly"
    inputs = {}
    for key, filename in deck["inputs"].items():
        if key != "snow":
            data = root / filename
            inputs[key] = digest(data)
            assert inputs[key] == hashes[str(data)], data
    return deck, inputs


def hills():
    assert (
        digest(MANIFEST)
        == "f457b53f661d60001ce9212a5a18a20036251ab7b8da0f9b6c5bbdb6daa42c49"
    )
    hashes = {s[66:]: s[:64] for s in MANIFEST.read_text().splitlines()}
    areas = defaultdict(list)
    with PANEL.open() as stream:
        for row in csv.DictReader(stream):
            ofes = areas[row["basin"], int(row["hill"])]
            assert int(row["ofe"]) == len(ofes) + 1
            ofes.append(Decimal(row["area"]))

    for (basin, hill), ofes in sorted(areas.items()):
        root = ARCHIVE / basin
        runs = root / "D-room/runs"
        deck, inputs = read_deck(runs, hill, True, hashes)
        assert (deck, inputs) == read_deck(root / "S-room/runs", hill, False, hashes)
        assert deck["years"] == {"cedar": 24, "blackwood": 46}[basin]
        slope = (runs / deck["inputs"]["slope"]).read_text().split()
        assert slope[:2] == ["97.5", str(len(ofes))]
        width = Decimal(slope[3])
        cursor = 4
        lengths = []
        for area in ofes:
            points = int(slope[cursor])
            length = Decimal(slope[cursor + 1])
            assert length * width == area, (basin, hill, length, width, area)
            lengths.append(length)
            cursor += 2 + 2 * points
        assert cursor == len(slope)
        yield (
            basin,
            hill,
            deck["years"],
            len(ofes),
            width,
            sum(lengths),
            sum(ofes),
            "/".join(map(str, lengths)),
        )


if __name__ == "__main__":
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(
        [
            "basin",
            "hill",
            "years",
            "ofes",
            "width_m",
            "length_m",
            "area_m2",
            "ofe_lengths_m",
        ]
    )
    writer.writerows(hills())
