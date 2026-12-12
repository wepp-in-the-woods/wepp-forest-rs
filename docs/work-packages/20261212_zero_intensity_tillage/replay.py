"""Compare flat soybean mulch with and without a zero-residue-intensity implement."""
import argparse
import csv
from pathlib import Path
import subprocess
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"


def stage(root, follow):
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").mkdir()
    with ZipFile(INPUTS) as archive:
        for name in archive.namelist():
            if name.startswith("donor/"):
                (runs / Path(name).name).write_bytes(archive.read(name))
        text = archive.read("Agriculture/corn,soybean-fall moldboard plow.man").decode()
    original = ("0.9800 0.9500 0\n4 # pcode - other \n"
                "0.0500 0.4000 0.9800 0.9500 0.0430 1.0000 0.1500")
    addition = "0 0 0\n10\n0.0500 0.4000 0 0 0.0430 1.0000 0.1500\n2\n1.4"
    assert text.count(original) == 1
    if follow:
        addition += "\n\nControl\nOrdinary implement\nZero residue intensities\n\n1  #landuse\n0 0 0\n4\n0.0500 0.4000 0 0 0.0430 1.0000 0.1500"
        text = text.replace("5  # Number of operation scenarios", "6  # Number of operation scenarios")
        text = text.replace("5 # ntill - number of operations", "6 # ntill - number of operations")
        for direction in (1, 2):
            last = f"  5  # op --- MOPL\n      0.203  # depth\n      {direction}  # type"
            assert text.count(last) == 1
            text = text.replace(last, last + "\n  305\n  6\n      0.050\n      1")
    (runs / "p2.man").write_text(text.replace(original, addition))
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "2"
    deck.write_text("\n".join(lines) + "\n")
    return deck


def run(args, label):
    root = (args.destination / label).resolve()
    deck = stage(root, label == "implement")
    with deck.open() as stdin, (root / "native.log").open("w") as out:
        subprocess.run([args.forest.resolve()], stdin=stdin, stdout=out,
                       stderr=subprocess.STDOUT, cwd=deck.parent, check=True)
    log = (root / "native.log").read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
    trace = {}
    for line in log.splitlines():
        row = line.split()
        if row[:1] in (["MIX_IN"], ["MIX_OUT"]) and row[1:5] == ["1", "305", "1", "1"]:
            assert row[0] not in trace
            trace[row[0]] = tuple(map(float, row[5:]))
            print(label, row)
    if label == "implement":
        assert trace.keys() == {"MIX_IN", "MIX_OUT"}
    native = {}
    for line in (root / "output/H2.wat.dat").read_text().splitlines():
        row = line.split()
        if row and row[0].isdigit():
            ofe, day, year = map(int, row[:3])
            native[ofe, year, day] = float(row[5])
    with (root / "rust.csv").open("w") as out:
        rust = subprocess.run([args.rust.resolve(), "run", deck, "--trace", "1", "305"],
                              stdout=out, stderr=subprocess.PIPE, text=True, check=True)
    (root / "rust.log").write_text(rust.stderr)
    event, = [line for line in rust.stderr.splitlines() if line.startswith("before_growth ")]
    print(label, event)
    with (root / "rust.csv").open() as stream:
        port = {(int(r["ofe"]), int(r["simulation_year"]), int(r["julian_day"])): float(r["runoff_mm"])
                for r in csv.DictReader(stream)}
    assert set(native) == set(port) == {(1, y, d) for y in (1, 2) for d in range(1, 366)}
    peak = max(native, key=lambda k: abs(port[k] - native[k]))
    print(label, "runoff mm: totals Forest/Rust, peak key, Rust minus Forest",
          sum(native.values()), sum(port.values()), peak, port[peak] - native[peak])
    return trace


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "rust", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    run(args, "control")
    trace = run(args, "implement")
    before, after = trace["MIX_IN"], trace["MIX_OUT"]
    assert before[:4] == after[:4] and before[0] == 2 and before[2:4] == (0., 0.)
    assert abs(before[4] - 1.4) < 1e-6 and before[4] == before[5]
    if max(abs(x - y) for x, y in zip(before[4:], after[4:])) > 1e-6:
        raise SystemExit("Zero residue intensity changed surface or buried soybean mass")


if __name__ == "__main__":
    main()
