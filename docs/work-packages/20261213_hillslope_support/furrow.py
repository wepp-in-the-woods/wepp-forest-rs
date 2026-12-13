"""Replay P2 in native Forest and check the two melt-only runoff events."""
import argparse
import csv
import datetime
from pathlib import Path

from replay import ROOT, execute

CASES = ("control", "furrow-fixed", "furrow-depletion", "furrow-both")


def read_rows(path):
    for line in path.read_text().splitlines():
        fields = line.split()
        if fields and fields[0].isdigit():
            yield fields


def check(folder, case, writer):
    water = {}
    for row in read_rows(folder / "output/H2.wat.dat"):
        ofe, day, year = map(int, row[:3])
        key = ofe, year, day
        assert key not in water
        water[key] = tuple(float(row[i]) for i in (4, 5, 18))
    assert set(water) == {(1, 1, day) for day in range(1, 366)}
    applied = sum(v[2] for v in water.values())
    total = sum(v[1] for v in water.values())
    events = {}
    for row in read_rows(folder / "output/H2.element.dat"):
        ofe, dom, month, year = map(int, row[:4])
        day = datetime.date(year, month, dom).timetuple().tm_yday
        if day in (347, 349):
            key = ofe, year, day
            assert key not in events
            events[key] = tuple(float(row[i]) for i in (5, 24, 25))
    assert set(events) == {(1, 1, 347), (1, 1, 349)}
    failures = 0
    for key, (runoff, rain, snow) in sorted(events.items()):
        liquid, wat_q, irrigation = water[key]
        assert liquid > 0 and irrigation == 0 and wat_q > 0
        assert abs(runoff - wat_q) <= 0.00051
        # Both dates have zero liquid rain after WINTER. The natural
        # runoff belongs to snow, including the snowy precipitation day.
        ok = rain == 0 and abs(snow - wat_q) <= 0.00051
        failures += int(not ok)
        writer.writerow([case, *key, liquid, irrigation, wat_q, runoff, rain, snow,
                         round(applied, 2), round(total, 9), "pass" if ok else "fail"])
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    args = parser.parse_args()
    args.work.mkdir(parents=True)
    with (ROOT / "inventory.csv").open() as stream:
        inventory = {r["run"]: r for r in csv.DictReader(stream)}
    failures = 0
    with (args.work / "furrow.csv").open("w", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow("case ofe year day rm_mm irr_mm wat_q_mm element_q_mm qrain_mm qsnow_mm annual_irr_mm annual_q_mm partition".split())
        for case in CASES:
            folder = args.work / case
            row = inventory[f"management/release_audit/{case}/p2.run"]
            status = execute(folder, row, args.forest.resolve(), "", True)
            if status != "ok":
                raise RuntimeError(f"{case} stopped with {status}")
            failures += check(folder, case, writer)
    if failures:
        raise SystemExit(f"{failures} melt runoff partitions failed")


if __name__ == "__main__":
    main()
