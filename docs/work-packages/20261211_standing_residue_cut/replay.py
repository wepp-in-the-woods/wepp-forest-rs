"""Check conservation across DECOMP's post-harvest standing residue cut."""
import argparse
from pathlib import Path
import subprocess
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"


def replay(binary, root, fraction, archive):
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").mkdir()
    for name in archive.namelist():
        if name.startswith("donor/"):
            (runs / Path(name).name).write_bytes(archive.read(name))
    text = archive.read("Agriculture/corn,soybean-fall moldboard plow.man").decode()
    none = "6   # residue man - <none>"
    assert text.count(none) == 2
    corn, _, soybean = text.rpartition(none)
    (runs / "p2.man").write_text(corn + f"4   # standing residue cut\n   289\n   {fraction}" + soybean)
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "2"
    deck.write_text("\n".join(lines) + "\n")
    log = root / "native.log"
    with deck.open() as inp, log.open("w") as out:
        subprocess.run([binary], stdin=inp, stdout=out, stderr=subprocess.STDOUT,
                       cwd=runs, check=True)
    text = log.read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in text
    stocks = []
    for tag in ("CUTBEFORE", "CUTAFTER"):
        [row] = [line.split() for line in text.splitlines() if line.split()[:1] == [tag]]
        assert list(map(int, row[1:4])) == [2, 289, 1]
        slots = int(row[4])
        stock = list(map(float, row[5:6 + slots]))
        types = list(map(int, row[6 + slots:]))
        assert len(types) == slots and slots > 1
        print(f"{fraction=} {tag}: {stock} kg/m²; crop types {types}")
        stocks.append(stock)
    before, after = stocks
    assert abs(after[0] - before[0] * (1 - fraction)) < 1e-6
    return before, sum(after) - sum(before)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with ZipFile(INPUTS) as archive:
        control, zero = replay(args.binary.resolve(), args.destination / "zero", 0., archive)
        cut, change = replay(args.binary.resolve(), args.destination / "half", 0.5, archive)
    assert control == cut and abs(zero) < 1e-6
    print(f"Change in standing plus flat dry matter during cut: {change:.9f} kg/m²")
    if abs(change) > 1e-6:
        raise SystemExit("Standing residue cut fails dry-matter conservation")


if __name__ == "__main__":
    main()
