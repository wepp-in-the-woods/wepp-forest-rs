"""Trace active root depth at perennial termination on the five-year alfalfa deck."""
import argparse
import csv
import subprocess
from pathlib import Path
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "rust", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    root = args.destination.resolve()
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").mkdir()
    with ZipFile(INPUTS) as archive:
        for member in archive.namelist():
            if member.startswith("donor/"):
                (runs / Path(member).name).write_bytes(archive.read(member))
        (runs / "p2.man").write_bytes(archive.read("Agriculture/alfalfa with cuttings.man"))
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "5"
    deck.write_text("\n".join(lines) + "\n")
    with deck.open() as inp, (root / "native.log").open("w") as out:
        subprocess.run([args.forest.resolve()], cwd=runs, stdin=inp, stdout=out,
                       stderr=subprocess.STDOUT, check=True)
    log = (root / "native.log").read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
    states = {}
    for line in log.splitlines():
        row = line.split()
        if row[:1] in (["ROOT_IN"], ["ROOT_OUT"]):
            assert (int(row[1]), int(row[3])) == (5, 1)
            key = int(row[2]), row[0]
            assert key not in states
            states[key] = tuple(map(float, row[4:]))
    for point in [(105, "ROOT_IN"), (105, "ROOT_OUT"), (106, "ROOT_IN"),
                  (129, "ROOT_OUT"), (130, "ROOT_OUT")]:
        print(point, states[point])
    with (root / "rust.csv").open("w") as out:
        run = subprocess.run([args.rust.resolve(), "run", deck, "--trace", "5", "106"],
                             stdout=out, stderr=subprocess.PIPE, text=True, check=True)
    (root / "rust.log").write_text(run.stderr)
    event, = [line for line in run.stderr.splitlines() if line.startswith("before_growth ")]
    print("Rust day 106:", event)
    fields = dict(token.split("=") for token in event.split()[1:])
    assert float(fields["root_m"]) == float(fields["biomass_kg_m2"]) == 0.
    native = {}
    for line in (root / "output/H2.wat.dat").read_text().splitlines():
        row = line.split()
        if row and row[0].isdigit():
            ofe, day, year = map(int, row[:3])
            key = ofe, year, day
            assert key not in native
            native[key] = float(row[5])
    port = {}
    with (root / "rust.csv").open() as stream:
        for row in csv.DictReader(stream):
            key = tuple(int(row[k]) for k in ("ofe", "simulation_year", "julian_day"))
            assert key not in port
            port[key] = float(row["runoff_mm"])
    assert native.keys() == port.keys() and len(port) == 1826
    peak = max(native, key=lambda k: abs(port[k] - native[k]))
    print("Runoff totals mm, Forest/Rust; largest daily delta key and both values:",
          sum(native.values()), sum(port.values()), peak, native[peak], port[peak])
    before = states[105, "ROOT_IN"]
    after = states[105, "ROOT_OUT"]
    assert before[1] == 105 and before[2] > 0 and before[3] > 0
    assert after[3:] == (0., 0., 0., 0.)
    if after[2] != 0.:
        raise SystemExit("PTGRP retained active root depth after terminating the perennial stand")


if __name__ == "__main__":
    main()
