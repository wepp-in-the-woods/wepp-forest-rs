"""Check the dry-matter balance of DECOMP's residue removal with disturbance."""
import argparse
from pathlib import Path
import subprocess
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"


def replay(binary, root, code, archive):
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").mkdir()
    for name in archive.namelist():
        if name.startswith("donor/"):
            (runs / Path(name).name).write_bytes(archive.read(name))
    text = archive.read("Agriculture/corn,soybean-fall moldboard plow.man").decode()
    source = ("0.9800 0.9500 0\n4 # pcode - other \n"
              "0.0500 0.4000 0.9800 0.9500 0.0430 1.0000 0.1500")
    assert text.count(source) == 1
    operation = (f"0.0 0.0 0\n{code} # remove residue\n"
                 "0.0500 0.4000 0.0 0.0 0.0430 1.0000 0.1500\n0.5")
    (runs / "p2.man").write_text(text.replace(source, operation))
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "2"
    deck.write_text("\n".join(lines) + "\n")
    with deck.open() as inp, (root / "native.log").open("w") as out:
        subprocess.run([binary], stdin=inp, stdout=out, stderr=subprocess.STDOUT,
                       cwd=runs, check=True)
    log = (root / "native.log").read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
    events = {}
    for line in log.splitlines():
        row = line.split()
        if row[:1] not in (["REMOVE_IN"], ["REMOVE_OUT"]):
            continue
        year, day, ofe, slots = map(int, row[1:5])
        assert (ofe, day) == (1, 305) and slots >= 2
        mass = list(map(float, row[5:]))
        assert len(mass) == 1 + 2 * slots
        key = (year, row[0])
        assert key not in events
        events[key] = mass[0], mass[1:1 + slots], mass[1 + slots:]
    assert len(events) == 4
    return events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with ZipFile(INPUTS) as archive:
        control, disturbed = [replay(args.binary.resolve(), args.destination / str(code),
                                     code, archive) for code in (11, 13)]
    assert control[1, "REMOVE_IN"] == disturbed[1, "REMOVE_IN"]
    failed = False
    for code, events in [(11, control), (13, disturbed)]:
        for year in (1, 2):
            standing, flat, buried = events[year, "REMOVE_IN"]
            standing_end, flat_end, buried_end = events[year, "REMOVE_OUT"]
            assert standing == standing_end
            assert all(abs(b - a * 0.5) < 1e-7 for a, b in zip(flat, flat_end))
            print(f"code {code}, year {year}: flat {flat} -> {flat_end}, "
                  f"buried {buried} -> {buried_end} kg/m²")
            if buried != buried_end:
                assert code == 13, "the undisturbed control changed buried residue"
                failed = True
    if failed:
        raise SystemExit("Zero incorporation during residue removal changed buried dry matter")


if __name__ == "__main__":
    main()
