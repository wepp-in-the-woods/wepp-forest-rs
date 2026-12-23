"""Compare all timed Rust reports, including standard Rust and common-work P11."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "20261222_profile"))
from scores import products, read

prior, current = map(Path, sys.argv[1:])
checked = 0
for row in read(current / "raw.csv"):
    if row["mode"] == "native":
        continue
    path = Path(row["series"], row["id"], row["rep"], row["mode"])
    expected = products(prior / path)
    assert expected and products(current / path) == expected, path
    checked += 1
print(checked, "Rust executions matched the previous release build")
