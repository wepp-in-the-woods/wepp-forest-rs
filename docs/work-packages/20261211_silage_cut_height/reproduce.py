"""Check PTGRA's year-two soybean silage yield against its crop-specific cutter."""
import argparse
from pathlib import Path
import subprocess
from zipfile import ZipFile


def replay(binary, destination, archive, cutter):
    runs = destination / "runs"
    runs.mkdir(parents=True)
    (destination / "output").mkdir()
    for member in archive.namelist():
        if member.startswith("donor/"):
            (runs / Path(member).name).write_bytes(archive.read(member))
    management = archive.read("Agriculture/corn,soybean-fall moldboard plow.man")
    option = b"6   # residue man - <none>"
    assert management.count(option) == 2
    first, _, tail = management.rpartition(option)
    management = first + b"3   # residue man - silage\n   236  # silage date" + tail
    original = b"0.15200 0.10000 0.00950"
    assert management.count(original) == 1
    (runs / "p2.man").write_bytes(management.replace(original, cutter + original[7:]))
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "2"
    deck.write_text("\n".join(lines) + "\n")
    log = destination / "native.log"
    with deck.open() as control, log.open("w") as output:
        subprocess.run([binary], stdin=control, stdout=output, stderr=subprocess.STDOUT,
                       cwd=runs, check=True)
    lines = log.read_text().splitlines()
    assert any("WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in line for line in lines)
    [row] = [line.split() for line in lines if line.split()[:2] == ["SILAGE", "2"]]
    assert [int(value) for value in row[1:6]] == [2, 236, 1, 1, 2]
    height, mass, phase_height, crop_height, actual = map(float, row[6:])
    assert abs(crop_height - float(cutter)) < 1e-7 and 0 < crop_height < height
    expected = mass * (height - crop_height) / height
    print(f"cutter {crop_height:.3f} m, phase-indexed height {phase_height:.5f} m, "
          f"actual {actual:.9f}, expected {expected:.9f} kg/m²")
    return height, mass, abs(actual - expected) < 1e-6


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path, help="Forest hillslope binary with trace.diff")
    parser.add_argument("destination", type=Path, help="new scratch directory")
    args = parser.parse_args()
    archive = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"
    with ZipFile(archive) as inputs:
        results = [replay(args.binary.resolve(), args.destination / name, inputs, height)
                   for name, height in [("cut", b"0.15200"), ("raised", b"0.25200")]]
    assert results[0][:2] == results[1][:2], "entering crop states differ"
    if not all(result[2] for result in results):
        raise SystemExit("PTGRA harvest disagrees with the harvested crop's cut height")


if __name__ == "__main__":
    main()
