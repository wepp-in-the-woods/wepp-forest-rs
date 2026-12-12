"""Check the dry-matter balance of DECOMP's area-weighted flat stock after disturbed residue addition."""
import argparse
from pathlib import Path
import subprocess
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"


def replay(binary, root, archive, native_intensities):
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
    operation = ("0.0 0.0 0\n12 # add residue\n"
                 "0.0500 0.4000 0.0 0.0 0.0430 1.0000 0.1500\n1\n0.1")
    if native_intensities:
        operation = source.replace("4 # pcode - other", "12 # add residue") + "\n1\n0.1"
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
        if row[:1] not in (["ADD_IN"], ["ADD_OUT"]):
            continue
        year, day, ofe = map(int, row[1:4])
        assert (ofe, day) == (1, 305)
        key = (year, row[0])
        assert key not in events
        events[key] = tuple(map(float, row[4:]))
    assert len(events) == 4
    return events


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with ZipFile(INPUTS) as archive:
        control, disturbed = [replay(args.binary.resolve(), args.destination / label, archive, active)
                              for label, active in [("zero", False), ("moldboard", True)]]
    assert control[1, "ADD_IN"] == disturbed[1, "ADD_IN"]
    failed = False
    for label, events in [("zero", control), ("moldboard", disturbed)]:
        for year in (1, 2):
            w, stand, flat, ridge, rill, _ = events[year, "ADD_IN"]
            assert abs(flat - (w * ridge + (1 - w) * rill)) < 1e-6
            w, retained, flat, ridge, rill, added = events[year, "ADD_OUT"]
            expected = w * ridge + (1 - w) * rill
            print(f"{label} year {year}: standing {stand} -> {retained}, added {added}, "
                  f"flat {flat}, weighted flat {expected:.9f} kg/m²")
            if abs(flat - expected) > 1e-6:
                assert label == "moldboard"
                failed = True
    if failed:
        raise SystemExit("DECOMP flat stock disagrees with its ridge and rill stocks")


if __name__ == "__main__":
    main()
