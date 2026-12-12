"""Replay a spring termination of carry-in winter wheat through fall replanting."""
import argparse
import csv
import subprocess
from pathlib import Path
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"
WHEAT = "Agriculture/winter wheat, continuous,no till.man"


def stage(root, operation):
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").mkdir()
    with ZipFile(INPUTS) as archive:
        for member in archive.namelist():
            if member.startswith("donor/"):
                (runs / Path(member).name).write_bytes(archive.read(member))
        management = archive.read(WHEAT).decode()
    token = "6   # residue man - <none>"
    assert management.count(token) == 1
    (runs / "p2.man").write_text(management.replace(token, operation))
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "1"
    deck.write_text("\n".join(lines) + "\n")
    return deck


def run(args, case, operation):
    root = (args.destination / case).resolve()
    deck = stage(root, operation)
    with deck.open() as inp, (root / "native.log").open("w") as out:
        subprocess.run([args.forest.resolve()], cwd=deck.parent, stdin=inp, stdout=out,
                       stderr=subprocess.STDOUT, check=True)
    log = (root / "native.log").read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
    states = {}
    for line in log.splitlines():
        row = line.split()
        if row[:1] in (["WHEAT_IN"], ["WHEAT_OUT"]):
            assert (int(row[1]), int(row[3])) == (1, 1)
            assert tuple(map(int, row[4:6])) == (274, 227)
            key = int(row[2]), row[0]
            assert key not in states
            states[key] = tuple(map(float, row[6:]))
    native = {}
    for line in (root / "output/H2.wat.dat").read_text().splitlines():
        row = line.split()
        if row and row[0].isdigit():
            ofe, day, year = map(int, row[:3])
            key = ofe, year, day
            assert key not in native
            native[key] = float(row[5])
    rustlog = root / "rust.log"
    with (root / "rust.csv").open("w") as out, rustlog.open("w") as err:
        subprocess.run([args.rust.resolve(), "run", deck, "--trace", "1", "195"],
                       stdout=out, stderr=err, check=True)
    event, = [line for line in rustlog.read_text().splitlines() if line.startswith("before_growth ")]
    print(case, "Rust day 195", event)
    with (root / "rust.csv").open() as stream:
        port = {}
        for row in csv.DictReader(stream):
            key = tuple(int(row[k]) for k in ("ofe", "simulation_year", "julian_day"))
            assert key not in port
            port[key] = float(row["runoff_mm"])
    assert native.keys() == port.keys() == {(1, 1, d) for d in range(1, 366)}
    peak = max(native, key=lambda k: abs(port[k] - native[k]))
    print(case, "runoff mm: Forest/Rust totals; peak key and Rust minus Forest delta:",
          sum(native.values()), sum(port.values()), peak, port[peak]-native[peak])
    for day in (170, 171, 195, 227, 274, 275):
        print(case, day, states[day, "WHEAT_OUT"])
    return states


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "rust", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    herb = run(args, "herbicide", "1  # terminate live plant\n   170")
    zero = run(args, "burn-zero", "2  # burn\n   170\n   0 0")
    full = run(args, "burn-full", "2  # burn\n   170\n   1 1")
    assert herb[170, "WHEAT_IN"] == zero[170, "WHEAT_IN"]
    assert zero[170, "WHEAT_IN"][1] > 0
    assert herb[170, "WHEAT_OUT"] == zero[170, "WHEAT_OUT"]
    for states in (herb, zero, full):
        assert states[170, "WHEAT_OUT"][:4] == (0., 0., 0., 0.)
        assert states[275, "WHEAT_OUT"][0] > 0
    assert all(herb[d, "WHEAT_OUT"][:4] == (0., 0., 0., 0.) for d in range(171, 227))
    for day in range(171, 227):
        if any(s[day, "WHEAT_OUT"][:4] != (0., 0., 0., 0.) for s in (zero, full)):
            raise SystemExit(f"Burned winter wheat resumed development on day {day} before replanting")


if __name__ == "__main__":
    main()
