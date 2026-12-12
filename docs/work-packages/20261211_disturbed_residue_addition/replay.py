"""Check the dry-matter balance of DECOMP's area-weighted flat stock after disturbed residue addition."""
import argparse
import csv
from pathlib import Path
import subprocess
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"


def replay(binary, root, archive, native_intensities, follow=False):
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
    if follow:
        # Append a sixth implement and follow each day-305 addition with
        # a 50% surface removal using nil soil and residue intensities.
        operation += "\n\nPickup\nResidue pickup\nTest control\n\n1  #landuse\n0 0 0\n11\n0 0 0 0 0 0 0\n0.5"
        text = text.replace("5  # Number of operation scenarios", "6  # Number of operation scenarios")
        text = text.replace("5 # ntill - number of operations", "6 # ntill - number of operations")
        for direction in (1, 2):
            last = f"  5  # op --- MOPL\n      0.203  # depth\n      {direction}  # type"
            assert text.count(last) == 1
            text = text.replace(last, last + "\n  305\n  6\n      0.000\n      1")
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
        key = (year, row[0], int(row[9]))
        assert key not in events
        events[key] = tuple(map(float, row[4:9] + row[10:]))
    assert len(events) == (8 if follow else 4)
    return events


def check_rust(binary, root, expected):
    path = root / "rust.csv"
    with path.open("w") as out:
        run = subprocess.run([binary, "run", root / "runs/p2.run", "--trace", "1", "305"],
                             stdout=out, stderr=subprocess.PIPE, text=True, check=True)
    [row] = [line for line in run.stderr.splitlines() if line.startswith("before_growth ")]
    fields = dict(token.split("=") for token in row.split()[1:])
    for key, value in [("standing_kg_m2", expected[1]), ("flat_kg_m2", expected[5]),
                       ("buried_kg_m2", expected[6])]:
        assert abs(float(fields[key]) - value) < 1e-6, (root, key, fields[key], value)
    with path.open() as stream:
        keys = [(int(r["ofe"]), int(r["simulation_year"]), int(r["julian_day"]))
                for r in csv.DictReader(stream)]
    assert keys == [(1, y, d) for y in (1, 2) for d in range(1, 366)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--rust-binary", type=Path, help="verify Rust stocks and daily keys")
    args = parser.parse_args()
    with ZipFile(INPUTS) as archive:
        control, disturbed = [replay(args.binary.resolve(), args.destination / label, archive, active)
                              for label, active in [("zero", False), ("moldboard", True)]]
        sequence = replay(args.binary.resolve(), args.destination / "sequence", archive, True, follow=True)
    assert control[1, "ADD_IN", 12] == disturbed[1, "ADD_IN", 12] == sequence[1, "ADD_IN", 12]
    failed = False
    for label, events in [("zero", control), ("moldboard", disturbed), ("sequence", sequence)]:
        for year in (1, 2):
            w, stand, flat, ridge, rill, initial_flat, initial_buried, _ = events[year, "ADD_IN", 12]
            assert abs(flat - (w * ridge + (1 - w) * rill)) < 1e-6
            w, retained, flat, ridge, rill, final_flat, final_buried, kind = events[year, "ADD_OUT", 12]
            expected = w * ridge + (1 - w) * rill
            print(f"{label} year {year}: standing {stand} -> {retained}, "
                  f"flat {flat}, weighted flat {expected:.9f} kg/m²")
            assert kind == 1
            # RESUP initializes the new buried slot to 1e-5 kg/m².
            delta = (retained - stand) + (final_flat - initial_flat) + (final_buried - initial_buried)
            if abs(delta - 0.10001) > 1e-6:
                failed = True
            if abs(flat - expected) > 1e-6 or abs(expected - 0.1) > 1e-6:
                failed = True
            if label == "sequence":
                assert events[year, "ADD_IN", 11] == events[year, "ADD_OUT", 12]
                after = events[year, "ADD_OUT", 11]
                before = events[year, "ADD_IN", 11]
                assert after[1] == before[1] and after[6] == before[6]
                assert abs(after[5] - 0.5 * before[5]) < 1e-6
    if failed:
        raise SystemExit("DECOMP failed the new cohort's placement or spatial mass check")
    if args.rust_binary:
        for label, events, last in [("zero", control, 12), ("moldboard", disturbed, 12),
                                    ("sequence", sequence, 11)]:
            check_rust(args.rust_binary.resolve(), args.destination / label, events[1, "ADD_OUT", last])


if __name__ == "__main__":
    main()
