"""Check a scheduled burn on carryover residue before spring planting."""
import argparse
from pathlib import Path
import subprocess
from zipfile import ZipFile

INPUTS = Path(__file__).resolve().parents[1] / "20261211_agricultural_management/inputs.zip"


def replay(binary, root, day, fraction):
    runs = root / "runs"
    runs.mkdir(parents=True)
    (root / "output").mkdir()
    with ZipFile(INPUTS) as archive:
        for name in archive.namelist():
            if name.startswith("donor/"):
                (runs / Path(name).name).write_bytes(archive.read(name))
        management = archive.read("Agriculture/corn,soybean-fall moldboard plow.man").decode()
    none = "6   # residue man - <none>"
    assert management.count(none) == 2
    first, _, rest = management.rpartition(none)
    (runs / "p2.man").write_text(first + f"2   # residue burn\n   {day}\n   {fraction} {fraction}" + rest)
    deck = runs / "p2.run"
    lines = deck.read_text().splitlines()
    assert lines[-3:] == ["0", "30", "0"]
    lines[-2] = "2"
    deck.write_text("\n".join(lines) + "\n")
    with deck.open() as stdin, (root / "native.log").open("w") as out:
        subprocess.run([binary], stdin=stdin, stdout=out, stderr=subprocess.STDOUT,
                       cwd=runs, check=True)
    log = (root / "native.log").read_text()
    assert "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
    stocks = {}
    for line in log.splitlines():
        row = line.split()
        if row[:1] in (["BURN_IN"], ["BURN_OUT"]):
            assert list(map(int, row[1:4])) == [2, day, 1]
            assert list(map(int, row[5:7])) == [130, 288]
            assert list(map(float, row[7:9])) == [fraction, fraction]
            assert row[0] not in stocks
            stocks[row[0]] = tuple(map(float, row[9:12]))
    assert stocks.keys() == {"BURN_IN", "BURN_OUT"}
    runoff = {}
    for line in (root / "output/H2.wat.dat").read_text().splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            ofe, jd, year = map(int, fields[:3])
            assert (ofe, year, jd) not in runoff
            runoff[ofe, year, jd] = float(fields[5])
    assert set(runoff) == {(1, y, d) for y in (1, 2) for d in range(1, 366)}
    print(day, fraction, stocks)
    return stocks, runoff


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    for day in (289, 100):
        cases = [replay(args.forest.resolve(), args.destination / f"d{day}-f{frac}", day, frac)
                 for frac in (0, 1)]
        (control, q0), (burn, q1) = cases
        assert control["BURN_IN"] == control["BURN_OUT"] == burn["BURN_IN"]
        standing, flat, buried = burn["BURN_IN"]
        assert standing > 0 and flat > 0 and burn["BURN_OUT"][2] == buried
        peak = max(q0, key=lambda key: abs(q1[key] - q0[key]))
        print("runoff totals mm (0%, 100%), largest daily delta mm and key:",
              sum(q0.values()), sum(q1.values()), q1[peak] - q0[peak], peak)
        if burn["BURN_OUT"][:2] != (0., 0.):
            raise SystemExit(f"Scheduled 100% residue burn left surface stock on day {day}")


if __name__ == "__main__":
    main()
