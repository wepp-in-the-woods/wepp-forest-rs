"""Compare initial frost storage and flux histories with corrected native Forest."""
import argparse
import csv
from functools import partial
from pathlib import Path

from replay import REPO, ROOT, compare, execute

# Treatment, frost and thaw (m). Only the scratch copies are modified.
CASES = [
    ("p2", .15, .02), ("control", 0., 0.), ("face", .20, .02),
    ("mixed", .15, .02), ("deep", .26, .02), ("surface", .15, 0.),
    ("limit", 1.80, 0.), ("warm", .15, .02),
]
FIELDS = {"runoff_mm": 5, "soil_water_total_mm": 20, "deep_percolation_mm": 9, "lateral_flow_mm": 12}


def prepare(tag, frost, thaw, deck):
    if tag in ("p2", "control"):
        return
    path = deck.with_suffix(".man")
    data = path.read_bytes()
    for old, new in [
        (b"75 150 0.15000", f"75 150 {frost:.5f}".encode()),
        (b"0.00000 0.02000 0.10000 0.20000", f"0.00000 {thaw:.5f} 0.10000 0.20000".encode()),
    ]:
        if data.count(old) != 1:
            raise ValueError(f"missing or ambiguous depth in {path}")
        data = data.replace(old, new)
    path.write_bytes(data)
    if tag == "mixed":
        (deck.parent / "frost.txt").write_text("1 10 4\n1.0 1.0 1.0 1e-05 1e-05 0.5\n")
    if tag == "warm":
        climate = deck.with_suffix(".cli")
        lines = climate.read_text().splitlines(keepends=True)
        day = lines[15].split()
        assert day[:3] == ["1", "1", "1"]
        day[7:9] = ["10", "4"]
        lines[15] = " ".join(day) + "\n"
        climate.write_text("".join(lines))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    args = parser.parse_args()
    work = args.work.resolve()
    work.mkdir(parents=True)
    rust = REPO / "target/release/wepp-forest-rs"
    with (ROOT / "inventory.csv").open() as f:
        inventory = {r["run"]: r for r in csv.DictReader(f)}
    with (work / "frost.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("case field rows ofe year day rust_mm forest_mm max_abs_mm rust_sum forest_sum".split())
        for tag, frost, thaw in CASES:
            case = "control" if tag == "control" else "frost-thaw"
            row = inventory[f"management/release_audit/{case}/p2.run"]
            for model, binary in (("rust", rust), ("forest", args.forest.resolve())):
                status = execute(work / tag / model, row, binary, "", model == "forest",
                                 prepare=partial(prepare, tag, frost, thaw))
                if status != "ok":
                    raise RuntimeError(f"{tag} {model} failed with {status}")
            for name, index in FIELDS.items():
                writer.writerow([tag, name, *compare(work / tag, row, name, index)])


if __name__ == "__main__":
    main()
