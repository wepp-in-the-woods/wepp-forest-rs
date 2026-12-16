"""Compare native and Rust chanwb.out with independent hillslope and loss inputs."""
from decimal import Decimal
from pathlib import Path
import sys


def records(path):
    rows = []
    for line in Path(path).read_text().splitlines():
        cells = line.split()
        if cells and cells[0].isdigit():
            year, day, element, channel, *water = map(Decimal, cells)
            assert (year, day, element, channel) == (1, len(rows) + 1, 2, 1)
            assert len(water) == 6
            rows.append(water)
    assert len(rows) == 365
    return rows


forest, rust = map(records, sys.argv[1:])
print("All quantities in m3 at 0.01 m3 precision. Differences are Forest minus Rust.")
for name, f, r in zip(("inflow", "outflow", "storage", "baseflow", "loss", "balance"),
                      zip(*forest), zip(*rust), strict=True):
    changes = [(day, a, b) for day, (a, b) in enumerate(zip(f, r), 1) if a != b]
    print(name, "differing days", len(changes))
    for day, a, b in changes:
        print(day, a, b, a - b)
    if name != "storage":
        print("Annual", name, sum(f), sum(r), sum(f) - sum(r))
    if name == "balance":
        assert not any(f) and not any(r), "daily budget failed"
