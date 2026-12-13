"""Replay ENRICH stops and changed controls with their full upstream histories."""
import argparse
import csv
import datetime
import json
import math
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from replay import HERE, REPO, ROOT, execute


def native_output(folder, start):
    output = folder / "output"
    wat, = output.glob("*.wat.dat")
    element, = output.glob("*.element.dat")
    water, leaving = {}, {}
    with wat.open() as stream:
        for line in stream:
            v = line.split()
            if v and v[0].isdigit():
                ofe, day, year = map(int, v[:3])
                key = ofe, year, day
                assert key not in water
                water[key] = float(v[5])
    with element.open() as stream:
        for line in stream:
            v = line.split()
            if v and v[0].isdigit():
                ofe, day, month, simulation = map(int, v[:4])
                date = datetime.date(start + simulation - 1, month, day)
                key = ofe, date.year, date.timetuple().tm_yday
                assert key in water and key not in leaving
                # SedLeave precedes QRain and QSnow. EffDur and Enrich
                # can touch in these fixed-width records (P24).
                leaving[key] = float(v[-3])
    return water, leaving


def compare(base, i, row, metrics, stops, impacts):
    start, years, ofes = (int(row[k]) for k in ("first_year", "years", "ofes"))
    expected = (datetime.date(start + years, 1, 1) - datetime.date(start, 1, 1)).days * ofes
    native, parent, fixed = [base / arm / str(i) / "case" for arm in ("native", "parent", "fixed")]
    water, leaving = native_output(native, start)
    assert len(water) == expected
    matched, changes = [], []
    event = None
    with (parent / "daily.csv").open() as old, (fixed / "daily.csv").open() as new:
        previous = csv.DictReader(old)
        for r in csv.DictReader(new):
            key = int(r["ofe"]), start - 1 + int(r["simulation_year"]), int(r["julian_day"])
            q, sed = float(r["runoff_mm"]), float(r["sed_leave_kg_m"])
            values = (q, water.pop(key), sed, leaving.pop(key, 0.))
            assert all(map(math.isfinite, values)) and min(values) >= 0
            p = next(previous, None)
            if p is None:
                if event is None:
                    event = (*key, *values)
            else:
                old_sed = float(p.pop("sed_leave_kg_m"))
                r.pop("sed_leave_kg_m")
                assert p == r, (row["run"], key)
                if old_sed != sed:
                    changes.append((*key, old_sed, sed, values[3]))
            matched.append((*key, *values))
        assert next(previous, None) is None and not water and not leaving
    name = row["run"]
    if event:
        message = (parent / "log").read_text().strip()
        target, supplies = message.removeprefix("ENRICH class supply deficit for routed load ").split(", class supplies ")
        supplied = math.fsum(json.loads(supplies))
        assert float(target) > supplied
        stops.writerow([name, *event, target, supplied])
    else:
        assert changes
        largest = max(changes, key=lambda t: abs(t[3] - t[4]))
        impacts.writerow([name, len(changes), *largest, math.fsum(t[4] - t[3] for t in changes)])
    for field, j in (("runoff_mm", 3), ("sed_leave_kg_m", 5), ("outlet_kg_m", 5)):
        rows = matched if field != "outlet_kg_m" else [r for r in matched if r[0] == ofes]
        peak = max(rows, key=lambda r: abs(r[j] - r[j + 1]))
        metrics.writerow([name, field, len(rows), *peak[:3], peak[j], peak[j + 1],
                          abs(peak[j] - peak[j + 1]), math.fsum(r[j] for r in rows),
                          math.fsum(r[j + 1] for r in rows)])
    return event is not None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("forest", type=Path)
    parser.add_argument("parent", type=Path)
    parser.add_argument("--rust", type=Path, default=REPO / "target/release/wepp-forest-rs")
    args = parser.parse_args()
    base = args.work.resolve()
    with (ROOT / "inventory.csv").open() as stream:
        inventory = {r["run"]: r for r in csv.DictReader(stream)}
    rows = [inventory[name] for name in (HERE / "supply_runs.txt").read_text().splitlines()]

    def replay(i):
        for arm, binary in (("native", args.forest), ("parent", args.parent), ("fixed", args.rust)):
            folder = base / arm / str(i)
            folder.mkdir(parents=True)
            row = rows[i]
            assert not row["wq_config"]
            status = execute(folder / "case", row, binary.resolve(), "", arm == "native")
            if status != "ok" and not (arm == "parent" and status.startswith("ENRICH class supply deficit")):
                raise RuntimeError((row["run"], arm, status))

    with ThreadPoolExecutor(6) as pool:
        list(pool.map(replay, range(len(rows))))
    with (base / "metrics.csv").open("w") as a, (base / "stops.csv").open("w") as b, (base / "controls.csv").open("w") as c:
        metrics, stops, impacts = [csv.writer(f, lineterminator="\n") for f in (a, b, c)]
        metrics.writerow("run field rows ofe year day rust forest max_abs rust_sum forest_sum".split())
        stops.writerow("run ofe year day rust_mm forest_mm rust_kg_m forest_kg_m rejected_load available_load".split())
        impacts.writerow("run changed ofe year day parent_kg_m rust_kg_m forest_kg_m sum_change_kg_m".split())
        count = sum(compare(base, i, row, metrics, stops, impacts) for i, row in enumerate(rows))
        assert count == 8


if __name__ == "__main__":
    main()
