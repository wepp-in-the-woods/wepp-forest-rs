"""Check standing corn residue after adding flat corn or soybean material."""
import argparse
import math
from pathlib import Path
import subprocess
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"


def replay(binary, root, archive, added_type):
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
    operation = ("0.0 0.0 0\n10 # flat residue addition\n"
                 f"0.0500 0.4000 0.0 0.0 0.0430 1.0000 0.1500\n{added_type}\n0.1")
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
    rows = {}
    for line in log.splitlines():
        row = line.split()
        if row[:1] in (["STAND_IN"], ["STAND_OUT"]):
            assert int(row[1]) == int(row[3]) == 1
            key = (int(row[2]), row[0])
            assert key not in rows
            rows[key] = tuple(map(float, row[4:]))
    assert len(rows) == 4
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    with ZipFile(INPUTS) as archive:
        corn, soy = [replay(args.binary.resolve(), args.destination / name, archive, typ)
                     for name, typ in [("corn", 1), ("soy", 2)]]
    for point in ["STAND_IN", "STAND_OUT"]:
        assert corn[305, point] == soy[305, point]
    crop, newest, initial, forcing, rate = corn[306, "STAND_IN"]
    assert crop == newest == 1 and abs(rate - 0.0065) < 1e-8
    assert soy[306, "STAND_IN"][:4] == (crop, 2, initial, forcing)
    assert forcing > 0 and corn[305, "STAND_OUT"][1] == initial
    expected = initial * math.exp(-forcing * 0.0065)
    assert abs(corn[306, "STAND_OUT"][0] - expected) < 1e-7
    for label, rows in [("corn", corn), ("soy", soy)]:
        print(label, "input (crop, newest flat type, standing, environment, rate)",
              rows[306, "STAND_IN"], "after decay and after flattening", rows[306, "STAND_OUT"])
    if abs(soy[306, "STAND_OUT"][0] - expected) > 1e-7:
        raise SystemExit("Flat soybean addition changes decay of the existing standing corn")


if __name__ == "__main__":
    main()
