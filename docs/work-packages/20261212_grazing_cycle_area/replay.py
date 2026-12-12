"""Check whether a future grazing cycle changes the current feed withdrawal."""
import argparse
from pathlib import Path
import subprocess
from zipfile import ZipFile


def run(args, label, later_area):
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
        "1 10000 500 0.6", "190", "191",
        f"1 {later_area} 500 0.6", "230", "231",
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
    before = records["GRAZE_IN", 1, 190, 1, 1]
    after, = records["GRAZE_OUT", 1, 190, 1, 1]
    print(label, "first cycle (shoots, area, digestibility, demand), retained shoots:", before, after)
    assert abs((before[0] - after) - before[3]) < 1e-7
    q = {}
    for line in (dest / "output/H2.wat.dat").read_text().splitlines():
        r = line.split()
        if r and r[0].isdigit():
            ofe, day, year = map(int, r[:3])
            key = ofe, year, day
            assert key not in q
            q[key] = float(r[5])
    return before, after, q


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "destination"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    a, retained_a, qa = run(args, "equal_areas", 10000)
    b, retained_b, qb = run(args, "larger_future_area", 20000)
    assert qa.keys() == qb.keys() and len(qa) == 365
    peak = max(qa, key=lambda k: abs(qa[k] - qb[k]))
    print("Full-year runoff (mm), peak key and daily values:", sum(qa.values()), sum(qb.values()),
          peak, qa[peak], qb[peak])
    expected = 0.1 * 500**0.75 / (0.6 * 10000)
    assert a[0] == b[0] and a[2] == b[2]
    assert a[1] == 10000 and abs(a[3] - expected) < 1e-8
    if b[1] != 10000 or abs(b[3] - expected) > 1e-8 or retained_a != retained_b:
        raise SystemExit("Future pasture area changed first-cycle grazing")
