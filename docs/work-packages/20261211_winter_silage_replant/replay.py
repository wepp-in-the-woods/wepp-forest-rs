"""Replay one year of winter wheat with a shared first silage harvest."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
from zipfile import ZipFile

PACKAGE = Path(__file__).resolve().parent
WHEAT = "Agriculture/winter wheat, continuous,no till.man"


def stage(archive, root, second_cut):
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").mkdir()
    for name in archive.namelist():
        if name.startswith("donor/"):
            (runs / Path(name).name).write_bytes(archive.read(name))
    text = archive.read(WHEAT).decode()
    header = "1  # looper; number of Yearly Scenarios"
    start = text.index("Year 1 ", text.index(header))
    end = text.index("#######################", start)
    original = text[start:end]
    cut = original.replace("6   # residue man - <none>", "3   # silage\n   227")
    assert cut != original
    # The two yearly entries govern the fall planting and the carry-in crop.
    text = text[:start] + (cut if second_cut else original) + cut + text[end:]
    text = text.replace(header, header.replace("1  #", "2  #"))
    old = "      1\t# year index\n      1\t# year index"
    assert text.count(old) == 1
    text = text.replace(old, old.replace("      1", "      2", 1))
    (runs / "p2.man").write_text(text)
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "1"
    deck.write_text("\n".join(lines) + "\n")
    return deck


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    states = {}
    with ZipFile(PACKAGE.parent / "20261211_agricultural_management/inputs.zip") as archive:
        for label, second in [("silage", True), ("control", False)]:
            root = args.destination / label
            deck = stage(archive, root, second)
            with deck.open() as inp, (root / "native.log").open("w") as log:
                subprocess.run([args.binary.resolve()], stdin=inp, stdout=log,
                               stderr=subprocess.STDOUT, cwd=deck.parent, check=True)
            log = (root / "native.log").read_text()
            assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
            assert "yield  2.227(kg/m**2)" in log
            states[label] = {int(row[2]): tuple(map(float, row[7:])) for line in log.splitlines()
                             if (row := line.split()) and row[0] == "WINTER"
                             and row[1] == "1" and row[3] == "1"}
    cut, control = states["silage"], states["control"]
    assert cut.keys() == control.keys() == set(range(268, 366))
    assert cut[274] == control[274] == (0., 0., 0.)
    assert control[275][0] > 0 and control[285][1] > 0
    for day in (274, 275, 285, 365):
        print(f"day {day}: silage {cut[day]}, control {control[day]}")
    if cut != control:
        raise SystemExit("Future silage selection changes pre-harvest winter wheat growth")
    wat = Path("output/H2.wat.dat")
    water = (args.destination / "silage" / wat).read_bytes()
    assert water == (args.destination / "control" / wat).read_bytes(), "paired water balances differ"


if __name__ == "__main__":
    main()
