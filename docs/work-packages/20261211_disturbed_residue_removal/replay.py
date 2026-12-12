"""Check the dry-matter balance of DECOMP's residue removal with disturbance."""
import argparse
import csv
from pathlib import Path
import subprocess
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"


def replay(binary, root, code, archive, *, native_intensities=False):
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
    if native_intensities:
        operation = source.replace("4 # pcode - other", f"{code} # remove residue") + "\n0.5"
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


def check_rust(binary, root, events):
    daily = root / "rust-daily.csv"
    with daily.open("w") as output:
        run = subprocess.run([binary, "run", root / "runs/p2.run", "--trace", "1", "305"],
                             stdout=output, stderr=subprocess.PIPE, text=True, check=True)
    [stocks] = [line for line in run.stderr.splitlines() if line.startswith("before_growth ")]
    values = dict(field.split("=") for field in stocks.split()[1:])
    standing, flat, buried = events[1, "REMOVE_OUT"]
    for field, expected in [("standing_kg_m2", standing), ("flat_kg_m2", sum(flat)),
                            ("buried_kg_m2", sum(buried))]:
        assert abs(float(values[field]) - expected) < 1e-6, (root, field, values[field], expected)
    with daily.open() as stream:
        rows = list(csv.DictReader(stream))
    keys = [(int(row["ofe"]), int(row["simulation_year"]), int(row["julian_day"])) for row in rows]
    assert keys == [(1, year, day) for year in (1, 2) for day in range(1, 366)]
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--rust-binary", type=Path, help="also check the Rust release replay")
    args = parser.parse_args()
    with ZipFile(INPUTS) as archive:
        control, disturbed = [replay(args.binary.resolve(), args.destination / str(code),
                                     code, archive) for code in (11, 13)]
        mixed = replay(args.binary.resolve(), args.destination / "mixed", 13, archive,
                       native_intensities=True)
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
    for year in (1, 2):
        stand, flat, buried = mixed[year, "REMOVE_IN"]
        end_stand, end_flat, end_buried = mixed[year, "REMOVE_OUT"]
        assert end_stand < stand
        for i, (surface, remaining, soil, end_soil) in enumerate(zip(flat, end_flat, buried, end_buried)):
            available = surface * 0.5 + (stand - end_stand if i == 0 else 0.)
            residual = available - remaining - (end_soil - soil)
            print(f"mixed year {year}, cohort {i+1}: balance {residual:.9f} kg/m²")
            if end_soil < soil or abs(residual) > 1e-6:
                failed = True
    if failed:
        raise SystemExit("Residue removal violates the cohort dry-matter balance")
    if args.rust_binary:
        binary = args.rust_binary.resolve()
        a = check_rust(binary, args.destination / "11", control)
        b = check_rust(binary, args.destination / "13", disturbed)
        assert a == b, "zero-intensity removal differs between codes 11 and 13"
        check_rust(binary, args.destination / "mixed", mixed)


if __name__ == "__main__":
    main()
