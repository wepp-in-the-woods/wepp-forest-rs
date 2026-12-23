"""Verify paired S8 run directories before comparing the outlet records."""

import csv
import hashlib
import sys
import tomllib
from pathlib import Path

from score import BASE, GRID


def paired(root, key):
    digest = hashlib.sha256()
    _, threshold, kcb = GRID[key]
    count = 0
    for unit in [*range(1, 602), "w0"]:
        watershed = unit == "w0"
        native = root / "native" / key
        rust = root / "final" / key
        if key == BASE:
            native = root.parent / "260430"
            if watershed:
                native /= "corrected-width"
        if not watershed:
            native /= f"hills/{unit}"
        native /= "runs"
        rust /= "runs"
        prefix = f"p{unit}"
        deck = rust / ("width.toml" if watershed else f"{prefix}.run.toml")
        config = tomllib.loads(deck.read_text())
        snow = native / "snow.txt"
        triple = (threshold, 100.0, 250.0)
        if threshold:
            assert tuple(map(float, snow.read_text().split())) == triple, snow
            assert config["inputs"]["snow"] == dict(
                zip(("rst", "newsnw", "ssd"), triple)
            ), deck
        else:
            assert not snow.exists() and "snow" not in config["inputs"], deck
        digest.update(f"{unit} {threshold} {kcb}\n".encode())
        common = [f"{prefix}.{ext}" for ext in ("cli", "man", "sol", "slp")]
        common.extend(["pmetpara.txt", "gwcoeff.txt"])
        if watershed:
            common.extend(["pw0.chn", "pw0.str", "chan.inp"])
        for name in common:
            data = (native / name).read_bytes()
            other = rust / ("width.slp" if name == "pw0.slp" else name)
            assert data == other.read_bytes(), (native / name, other)
            if name == "pmetpara.txt":
                assert [
                    float(line.split(b",")[1]) for line in data.splitlines()[1:]
                ] == [kcb] * 40
            digest.update(f"{name} {hashlib.sha256(data).hexdigest()}\n".encode())
            count += 1
    return key, count, digest.hexdigest()


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(["case", "matched_files", "paired_inputs_sha256"])
    for case in sys.argv[2:] or GRID:
        writer.writerow(paired(Path(sys.argv[1]), case))
