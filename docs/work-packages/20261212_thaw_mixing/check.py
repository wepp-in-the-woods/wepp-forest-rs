"""Test direct transitions from a partially thawed surface cell into a fully frozen cell."""
from pathlib import Path
import sys

starts = {}
checked = []
errors = []
for line in Path(sys.argv[1]).open():
    r = line.split()
    if not r or r[0] != "PATH":
        continue
    key = tuple(map(int, r[1:4]))
    elapsed, layer, cell, thaw, temp, cover, scale, observed, flux, pond = map(float, r[4:14])
    if layer != 1 or not .001 <= thaw < .01:
        continue
    if elapsed == 0:
        if cell == 1 and r[20] == "3" and r[24] == "1":
            starts[key] = float(r[17])
        continue
    if cell != 2 or key not in starts or r[24] != "1":
        continue
    density, depth, reserve, theta, frozen, ice = map(float, r[14:20])
    assert frozen == ice == 0.
    k = (.5096 + 7.4493 * theta - 8.7484 * theta**2) * (.0014139 * density - 1.0588) * scale
    expected = (cover / .05 if cover > .001 else 0.) + depth / 10 / k
    row = key, starts[key], theta, elapsed, observed, expected, flux, temp / expected
    checked.append(row)
    if abs(observed - expected) > 1e-7:
        errors.append(row)
print("Checked", len(checked), "mismatches", len(errors))
if errors:
    print("First", errors[0])
    print("Largest flux error", max(errors, key=lambda row: abs(row[-1] - row[-2])))
    raise SystemExit(1)
assert checked
