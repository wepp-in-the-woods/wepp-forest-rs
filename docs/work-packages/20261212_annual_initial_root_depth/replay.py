"""Check January 1 rooting depth and shallow root mass in established winter wheat."""
import argparse
import csv
import math
from pathlib import Path
import subprocess
from zipfile import ZipFile


def replay(args, case):
    dest = args.destination.resolve() / case
    runs = dest / "runs"
    runs.mkdir(parents=True)
    (dest / "output").mkdir()
    archive = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"
    with ZipFile(archive) as z:
        for name in z.namelist():
            if name.startswith("donor/"):
                (runs / Path(name).name).write_bytes(z.read(name))
        management = z.read("Agriculture/winter wheat, continuous,no till.man")
    if case != "archived":
        old = b"1.10000 0.20000 90 150"
        assert management.count(old) == 1
        management = management.replace(old, b"1.10000 0.80000 90 150")
    if case == "shallow":
        old = b"0.00500 1.49989 0.25000"
        assert management.count(old) == 1
        management = management.replace(old, b"0.00500 0.15000 0.25000")
    (runs / "p2.man").write_bytes(management)
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "1"
    deck.write_text("\n".join(lines) + "\n")
    with deck.open() as inp, (dest / "native.log").open("w") as out:
        subprocess.run([args.forest.resolve()], cwd=runs, stdin=inp, stdout=out,
                       stderr=subprocess.STDOUT, check=True)
    log = (dest / "native.log").read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
    row, = [s.split() for s in log.splitlines() if s.strip().startswith("INITIAL_ANNUAL_ROOT")]
    assert row[1] == "1"
    cover, height, ratio, crop_max, soil, depth, mass, shallow, second = map(float, row[2:])
    expected = min(height * ratio, crop_max, soil)
    assert math.isclose(cover, 0.2 if case == "archived" else 0.8, abs_tol=1e-6)
    assert math.isclose(crop_max, 0.15 if case == "shallow" else 1.49989, abs_tol=1e-6)
    # INIT1 partitions all live roots to the top 15 cm up to and including 0.15 m.
    # The next band through 30 cm splits the stock 60% / 40%.
    fraction = 1.0 if expected <= 0.15000001 else 0.6
    assert 0 < expected < 0.30
    expected_mass = -math.log1p(-cover) / 5.2 * ratio
    assert math.isclose(mass, expected_mass, abs_tol=1e-7)
    with (dest / "rust.csv").open("w") as out, (dest / "rust.log").open("w") as err:
        subprocess.run([args.rust.resolve(), "run", deck, "--trace", "1", "1"], cwd=runs,
                       stdout=out, stderr=err, check=True)
    trace, = [s for s in (dest / "rust.log").read_text().splitlines()
              if s.startswith("before_growth ")]
    port_depth = float(dict(v.split("=") for v in trace.split()[1:])["root_m"])
    print(case, "INIT1 OFE, cover, height, ratio, crop/soil limits, depth, root mass, "
          "0-15 and 15-30 cm mass:", *row[1:])
    print("Expected depth (m), expected top mass (kg/m²), Rust day 1 depth (m):",
          expected, fraction * mass, port_depth)
    native = {}
    for line in (dest / "output/H2.wat.dat").read_text().splitlines():
        r = line.split()
        if r and r[0].isdigit():
            ofe, day, year = map(int, r[:3])
            key = ofe, year, day
            assert key not in native
            native[key] = float(r[5])
    port = {}
    with (dest / "rust.csv").open() as stream:
        for r in csv.DictReader(stream):
            key = tuple(int(r[k]) for k in ("ofe", "simulation_year", "julian_day"))
            assert key not in port
            port[key] = float(r["runoff_mm"])
    assert native.keys() == port.keys() and len(port) == 365
    peak = max(native, key=lambda k: abs(port[k] - native[k]))
    print("Annual runoff (Forest/Rust mm), peak key and daily runoff:", sum(native.values()),
          sum(port.values()), peak, native[peak], port[peak])
    if abs(depth - expected) > 1e-7 or abs(shallow - fraction * mass) > 1e-7 or abs(
            second - (1. - fraction) * mass) > 1e-7:
        raise SystemExit("INIT1 annual rooting depth or layer partition violates the crop limit")
    assert abs(port_depth - expected) < 1e-7, "Rust annual rooting depth exceeds its crop limit"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "rust", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    for case in ("archived", "established", "shallow"):
        replay(args, case)
