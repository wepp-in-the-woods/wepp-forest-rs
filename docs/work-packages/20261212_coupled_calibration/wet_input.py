"""Report missing wet N on snow-free days of the staged annual control."""
import csv
from datetime import date, timedelta
from pathlib import Path
import sys

folder = Path(sys.argv[1])
air = (folder / "runs/air").read_text().splitlines()
assert air[9] == "1" and float(air[14]) == 2 and float(air[23]) == 0
with (folder / "ledger.csv").open() as stream:
    wet = {date(int(r["year"]), int(r["month"]), int(r["day"])): float(r["wet"])
           for r in csv.DictReader(stream) if r["ofe"] == r["species"] == "1"}
assert len(wet) == 1095
missing = []
previous = None
for line in (folder / "output/H1.wat.dat").read_text().splitlines():
    row = line.split()
    if row[:1] != ["1"]:
        continue
    day = date(int(row[2]), 1, 1) + timedelta(days=int(row[1]) - 1)
    precip, liquid, snow, irrigation = (float(row[k]) for k in (3, 4, 15, 18))
    actual = wet.pop(day)
    if previous == snow == irrigation == 0 and precip == liquid > 0 and actual == 0:
        missing.append((day.isoformat(), precip, 0.02 * precip, actual))
    previous = snow
assert not wet and day == date(2007, 12, 31)
print("OFE 1, date, mm, expected and reported kg N/ha")
if missing:
    print("first", *missing[0])
    print("largest", *max(missing, key=lambda r: r[2]))
print("days", len(missing), "missing kg N/ha", sum(r[2] for r in missing))
