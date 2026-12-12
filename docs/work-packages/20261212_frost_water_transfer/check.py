"""Identify changes that pass the ST depth threshold but leave the mesh untouched."""
from pathlib import Path
import sys

before = {}
skipped = []
for line in Path(sys.argv[1]).open():
    r = line.split()
    if r[:1] not in (["BEFORE"], ["AFTER"]) or r[5] != "1":
        continue
    key = tuple(map(int, r[1:5]))
    st, yst, dz, dry, reserve, *fine = map(float, r[6:])
    if r[0] == "BEFORE":
        before[key] = (reserve, fine)
        continue
    if abs(st - yst) <= 1e-7 or before.pop(key) != (reserve, fine):
        continue
    if reserve or any(fine[1::2]):
        continue
    original = sum(theta - dry for theta in fine[::2]) * dz / (len(fine) // 2)
    if abs(original - yst) < 3e-8:
        skipped.append((key, (st - yst) * 1000, (st - yst) / dz))
print("Unchanged open layers", len(skipped))
print("First (year, day, OFE, layer), delta mm, delta theta", skipped[0])
print("Largest by magnitude", max(skipped, key=lambda v: abs(v[1])))
assert skipped[0][0] == (1, 116, 1, 9)
