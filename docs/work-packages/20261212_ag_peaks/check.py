"""Compare staged agricultural runs and test independence from future tillage."""
import csv
import math
import shutil
import subprocess
import sys
from pathlib import Path

forest, rust, staged, dest = (Path(a).resolve() for a in sys.argv[1:])
dest.mkdir()
fields = ("runoff_mm", "peak_mm_h", "sed_leave_kg_m")


def native(case):
    with (case / "runs/p2.run").open() as deck, (case / "log").open("w") as log:
        subprocess.run([forest], cwd=case / "runs", stdin=deck, stdout=log, check=True)
    events = {}
    exports = {}
    for line in (case / "log").read_text().splitlines():
        row = line.split()
        if row[:1] == ["AGVAL"]:
            key = tuple(map(int, row[1:4]))
            assert key not in events
            events[key] = float(row[4])
        elif row[:1] == ["AGEXPORT"]:
            # Single-OFE decks start in year 1. SLOSS includes side export
            # from held contours in AVSOLE, while OFELOD only goes downslope.
            key = tuple(map(int, row[1:4]))
            assert key not in exports
            exports[key] = float(row[4])
    daily = {}
    for line in (case / "output/H2.wat.dat").read_text().splitlines():
        row = line.split()
        if row and row[0].isdigit():
            plane, day, year = map(int, row[:3])
            key = plane, year, day
            q = float(row[5])
            assert key not in daily and (q == 0 or key in events)
            assert q == 0 or key in exports
            daily[key] = (q, events.get(key, 0.), exports.get(key, 0.))
    assert exports.keys() <= daily.keys()
    assert events.keys() <= daily.keys()
    # The LOSS report independently accumulates profile export and
    # publishes annual mass to 0.001 kg for these single-OFE decks.
    width = float((case / "runs/p2.slp").read_text().splitlines()[2].split()[1])
    years = max(year for _, year, _ in daily)
    loss = (case / "output/H2.loss.dat").read_text()
    section = loss.split("A.  AVERAGE ANNUAL SEDIMENT LEAVING PROFILE")[-1]
    reported = float(section.splitlines()[2].split()[0])
    calculated = math.fsum(exports.values()) * width / years
    assert abs(calculated - reported) <= 0.00051, (case, calculated, reported)
    return daily


def stage(source, name):
    case = dest / name
    shutil.copytree(source / "runs", case / "runs")
    (case / "output").mkdir()
    return case


pairs = {}
for source in sorted(staged.iterdir()):
    ref = native(stage(source, source.name))
    with (source / "daily.csv").open() as stream:
        for row in csv.DictReader(stream):
            key = tuple(int(row[f]) for f in ("ofe", "simulation_year", "julian_day"))
            pairs[source.name, *key] = ref.pop(key), tuple(float(row[f]) for f in fields)
    assert not ref
assert len(pairs) == 19349
for i, field in enumerate(fields):
    active = {k: (a[i], b[i]) for k, (a, b) in pairs.items() if a[i] or b[i]}
    errors = {k: abs(x-y) for k, (x, y) in active.items()}
    worst = max(errors, key=errors.get)
    aggregate = max if i == 1 else math.fsum
    print(field, len(active), [aggregate(v) for v in zip(*active.values())],
          "MAE", math.fsum(errors.values()) / len(active), "worst", worst, active[worst])
    if i == 1:
        misses = [k for k, error in errors.items() if error > 0.01]
        print(len(misses), "outside 0.01 mm/h")
        for k in misses:
            print(k, active[k])
        assert not any("0.5% contours" in k[0] for k in misses)

source = staged / "fallow tilled"
case = stage(source, "future")
man = case / "runs/p2.man"
old = "0.0150 1.0000 0.0500"
text = man.read_text()
assert text.count(old) == 1
man.write_text(text.replace(old, "0.0200 1.0000 0.0500"))
daily = native(case)
control = (source / "daily.csv").read_bytes().splitlines()
variant = subprocess.check_output([rust, "run", case / "runs/p2.run"]).splitlines()
assert len(control) == len(variant) == 366
assert control[:135] == variant[:135]
assert control[135:] != variant[135:], "implement change had no effect after application"
for key, result in daily.items():
    if key[2] < 135:
        original = pairs[source.name, *key][0]
        if original != result:
            raise AssertionError(("future implement affected Forest", key, original, result))
assert any(result != pairs[source.name, *key][0] for key, result in daily.items()
           if key[2] >= 135), "Forest ignored the applied operation"
assert not misses, "peak difference exceeded 0.01 mm/h"
