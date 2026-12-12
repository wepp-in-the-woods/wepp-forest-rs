"""Replay the archived winter-wheat rotation and check its initial live canopy."""
import argparse
import csv
import math
from pathlib import Path
import subprocess
from zipfile import ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "rust", "destination"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--bare", action="store_true", help="start with zero live canopy cover")
    args = parser.parse_args()
    work = args.destination.resolve()
    runs = work / "runs"
    runs.mkdir(parents=True)
    (work / "output").mkdir()
    package = Path(__file__).resolve().parents[1] / "20261211_agricultural_management"
    with ZipFile(package / "inputs.zip") as archive:
        for name in archive.namelist():
            if name.startswith("donor/"):
                (runs / Path(name).name).write_bytes(archive.read(name))
        management = archive.read("Agriculture/winter wheat, continuous,no till.man")
        if args.bare:
            original = b"1.10000 0.20000 90 150"
            assert management.count(original) == 1
            management = management.replace(original, b"1.10000 0.00000 90 150")
        (runs / "p2.man").write_bytes(management)
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "1"
    deck.write_text("\n".join(lines) + "\n")
    with deck.open() as inp, (work / "native.log").open("w") as log:
        subprocess.run([args.forest.resolve()], stdin=inp, stdout=log, stderr=subprocess.STDOUT,
                       cwd=runs, check=True)
    log = (work / "native.log").read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
    rows = [line.split() for line in log.splitlines() if line.strip()]
    init, = [row for row in rows if row[0] == "INIT_CANOPY"]
    assert int(init[1]) == 1
    cover, mass, live = map(float, init[2:])
    assert abs(cover - (0. if args.bare else 0.2)) < 1e-7
    assert math.isclose(mass, -math.log1p(-cover) / 5.2, abs_tol=1e-7)
    event = next(row for row in rows if row[0] == "IDAT_CANOPY")
    assert event[1:4] == ["1", "6", "1"]
    cover, shoots, event_live, rain, melt, capacity = map(float, event[4:])
    assert abs(shoots - mass) < 1e-7 and rain == 0 and abs(melt - 0.0026) < 1e-8
    kg_ha = 10000 * shoots
    expected_mm = cover * (0.000627 * kg_ha - 3.73349e-8 * kg_ha**2)
    print("INIT1 and first IDAT records:", init, event)
    print("IDAT canopy capacity (mm), observed and expected:", 1000 * capacity, expected_mm)
    with (work / "rust.csv").open("w") as out, (work / "rust.log").open("w") as err:
        subprocess.run([args.rust.resolve(), "run", deck, "--trace", "1", "6"],
                       cwd=runs, stdout=out, stderr=err, check=True)
    native = {}
    for line in (work / "output/H2.wat.dat").read_text().splitlines():
        row = line.split()
        if row and row[0].isdigit():
            ofe, day, year = map(int, row[:3])
            key = ofe, year, day
            assert key not in native
            native[key] = float(row[5])
    port = {}
    with (work / "rust.csv").open() as stream:
        for row in csv.DictReader(stream):
            key = tuple(int(row[k]) for k in ("ofe", "simulation_year", "julian_day"))
            assert key not in port
            port[key] = float(row["runoff_mm"])
    assert native.keys() == port.keys() and len(port) == 365
    peak = max(native, key=lambda k: abs(native[k] - port[k]))
    print("Runoff (mm), Forest/Rust totals and largest daily gap:",
          sum(native.values()), sum(port.values()), peak, native[peak], port[peak])
    if abs(live - mass) > 1e-7 or abs(event_live - shoots) > 1e-7 or abs(
            1000 * capacity - expected_mm) > 1e-6:
        raise SystemExit("Initialized live shoots are missing from canopy interception")


if __name__ == "__main__":
    main()
