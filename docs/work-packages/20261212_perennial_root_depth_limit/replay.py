"""Check perennial rooting depth against both crop and soil limits."""
import argparse
import csv
import subprocess
from pathlib import Path
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"
MAN = "Agriculture/corn,soybean,wheat,alfalfa(4yrs)- conv till.man"


def replay(args, label):
    root = (args.destination / label).resolve()
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").mkdir()
    with ZipFile(INPUTS) as archive:
        for name in archive.namelist():
            if name.startswith("donor/"):
                (runs / Path(name).name).write_bytes(archive.read(name))
        text = archive.read(MAN).decode()
    old = "2.40008 0.33000 0.60002"
    assert text.count(old) == 1
    if label == "shallow":
        text = text.replace(old, "0.60000 0.33000 0.60002")
    (runs / "p2.man").write_text(text)
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "7"
    deck.write_text("\n".join(lines) + "\n")
    with deck.open() as inp, (root / "native.log").open("w") as log:
        subprocess.run([args.forest.resolve()], cwd=runs, stdin=inp, stdout=log,
                       stderr=subprocess.STDOUT, check=True)
    log = (root / "native.log").read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
    rows = {}
    for line in log.splitlines():
        row = line.split()
        if row[:1] in (["ROOT_STEP_IN"], ["ROOT_STEP_OUT"]):
            year, day, ofe, crop = map(int, row[1:5])
            assert (ofe, crop) == (1, 5)
            key = year, day, row[0]
            assert key not in rows
            rows[key] = tuple(map(float, row[5:]))
    assert rows and len(rows) % 2 == 0
    violations = []
    for year, day, tag in sorted(rows):
        if tag == "ROOT_STEP_OUT":
            before = rows[year, day, "ROOT_STEP_IN"]
            after = rows[year, day, tag]
            if after[0] > min(after[2], after[4]) + 1e-6:
                violations.append((year, day, before, after))
    if violations:
        print(label, "first violation (year, day, entering, outgoing):", violations[0])
        print("largest root depth in violating updates:", max(v[3][0] for v in violations))
    with (root / "rust.csv").open("w") as out:
        run = subprocess.run([args.rust.resolve(), "run", deck, "--trace", "7", "312"],
                             stdout=out, stderr=subprocess.PIPE, text=True, check=True)
    (root / "rust.log").write_text(run.stderr)
    event, = [line for line in run.stderr.splitlines() if line.startswith("before_growth ")]
    fields = dict(item.split("=") for item in event.split()[1:])
    print(label, "Rust day 312 entering depth (m)", fields["root_m"])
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
    assert native.keys() == port.keys() and len(port) == 2556
    peak = max(native, key=lambda k: abs(port[k] - native[k]))
    print(label, "runoff mm, Forest/Rust totals; peak key and daily values:",
          sum(native.values()), sum(port.values()), peak, native[peak], port[peak])
    if violations:
        raise SystemExit("GROW exceeded the alfalfa rooting-depth limit")
    if label == "shallow":
        before = rows[7, 288, "ROOT_STEP_IN"]
        after = rows[7, 288, "ROOT_STEP_OUT"]
        assert abs(before[0] - 0.599661171) < 1e-7
        assert after[0] == after[2] and abs(after[1] - 0.539879978) < 1e-7
    _, _, crop_limit, _, soil_depth, _, _ = rows[7, 311, "ROOT_STEP_OUT"]
    assert float(fields["root_m"]) <= min(crop_limit, soil_depth) + 1e-6


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "rust", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    for label in ("control", "shallow"):
        replay(args, label)
