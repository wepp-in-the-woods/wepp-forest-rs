"""Check whether a future grazing cycle changes the current feed withdrawal."""
import argparse
import csv
from pathlib import Path
import subprocess
from zipfile import ZipFile


def run(args, label, later_area, later_digest, animals):
    dest = args.destination.resolve() / label
    runs = dest / "runs"
    runs.mkdir(parents=True)
    (dest / "output").mkdir()
    archive = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"
    with ZipFile(archive) as assets:
        for entry in assets.namelist():
            if entry.startswith("donor/"):
                (runs / Path(entry).name).write_bytes(assets.read(entry))
        man = assets.read("Agriculture/alfalfa with cuttings.man").decode().splitlines()
    start, = [i for i, line in enumerate(man) if "3 # number of cuttings" in line]
    assert "crop management - <cutting>" in man[start - 1]
    assert [s.split()[0] for s in man[start + 1:start + 4]] == ["152", "196", "244"]
    man[start - 1:start + 4] = [
        "2 # grazing", "2 # cycles",
        f"{animals[0]} 10000 500 0.6", "190", "191",
        f"{animals[1]} {later_area} 500 {later_digest}", "230", "231",
    ]
    (runs / "p2.man").write_text("\n".join(man) + "\n")
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "1"
    deck.write_text("\n".join(lines) + "\n")
    with deck.open() as inp, (dest / "native.log").open("w") as out:
        subprocess.run([args.forest.resolve()], stdin=inp, stdout=out, stderr=subprocess.STDOUT,
                       cwd=runs, check=True)
    log = (dest / "native.log").read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
    records = {}
    for line in log.splitlines():
        r = line.split()
        if r and r[0] in ("GRAZE_IN", "GRAZE_OUT"):
            key = (r[0], *map(int, r[1:5]))
            assert key not in records
            records[key] = tuple(map(float, r[5:]))
    assert len(records) == 4
    pulls = []
    for i, day in enumerate((190, 230), start=1):
        before = records["GRAZE_IN", 1, day, 1, i]
        after, = records["GRAZE_OUT", 1, day, 1, i]
        assert abs(before[0] - after - before[3]) < 1e-7
        pulls.append((before, after))
        print(label, day, "shoots, area, digestibility, demand:", before, "retained:", after)
    q = {}
    for line in (dest / "output/H2.wat.dat").read_text().splitlines():
        r = line.split()
        if r and r[0].isdigit():
            ofe, day, year = map(int, r[:3])
            key = ofe, year, day
            assert key not in q
            q[key] = float(r[5])
    port_stocks = {}
    if args.rust:
        # Compare the next morning with an identical-history zero-herd control.
        for day in (190, 191, 230, 231):
            with (dest / "rust.csv").open("w") as out:
                result = subprocess.run([args.rust.resolve(), "run", deck, "--trace", "1", str(day)],
                                        cwd=runs, stdout=out, stderr=subprocess.PIPE, text=True, check=True)
            (dest / f"rust-{day}.log").write_text(result.stderr)
            row, = [line for line in result.stderr.splitlines() if line.startswith("before_growth ")]
            port_stocks[day] = float(dict(v.split("=") for v in row.split()[1:])["biomass_kg_m2"])
        port = {}
        with (dest / "rust.csv").open() as stream:
            for row in csv.DictReader(stream):
                key = tuple(int(row[k]) for k in ("ofe", "simulation_year", "julian_day"))
                assert key not in port
                port[key] = float(row["runoff_mm"])
        assert q.keys() == port.keys() and len(q) == 365
        peak = max(q, key=lambda k: abs(q[k] - port[k]))
        print(label, "Forest/Rust runoff totals (mm); peak key and values:",
              sum(q.values()), sum(port.values()), peak, q[peak], port[peak])
    return pulls, q, port_stocks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "destination"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--rust", type=Path, help="also replay the Rust hillslope executable")
    args = parser.parse_args()
    cases = [
        ("equal_areas", 10000, 0.6, (1, 1)),
        ("larger_future_area", 20000, 0.6, (1, 1)),
        ("changed_future_digest", 10000, 0.8, (1, 1)),
        ("no_first_herd", 10000, 0.6, (0, 1)),
        ("no_second_herd", 10000, 0.6, (1, 0)),
    ]
    results = {label: run(args, label, area, digest, animals)
               for label, area, digest, animals in cases}
    for label, area, digest, animals in cases:
        pulls, runoff, stocks = results[label]
        assert len(runoff) == 365
        for i, (day, cycle_area, cycle_digest) in enumerate([(190, 10000, 0.6), (230, area, digest)]):
            before, after = pulls[i]
            expected = 0.1 * 500**0.75 * animals[i] / (cycle_digest * cycle_area)
            if before[1] != cycle_area or abs(before[2] - cycle_digest) > 1e-6 or abs(before[3] - expected) > 1e-8:
                raise SystemExit(f"{label}: wrong grazing cycle inputs on day {day}")
            if args.rust and label in ("equal_areas", "larger_future_area", "changed_future_digest"):
                control = results[("no_first_herd", "no_second_herd")[i]][2]
                assert stocks[day] == control[day]
                assert abs(control[day + 1] - stocks[day + 1] - expected) < 2e-7
        if label in ("larger_future_area", "changed_future_digest"):
            assert pulls[0] == results["equal_areas"][0][0]
