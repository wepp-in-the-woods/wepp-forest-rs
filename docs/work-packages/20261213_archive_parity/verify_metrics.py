"""Verify the latest archive without replacing the historical baseline."""
import csv
from pathlib import Path
import re
import sys

PACKAGE = Path(__file__).resolve().parent


def rows(path):
    with path.open() as stream:
        result = {}
        for row in csv.DictReader(stream):
            key = row["id"], row["field"]
            if key in result:
                raise ValueError(f"{path} repeats {key}")
            result[key] = row
        return result


def verify(replay):
    if (PACKAGE / "status.csv").read_bytes() != (replay / "status.csv").read_bytes():
        raise ValueError("status.csv changed")
    expected = rows(PACKAGE / "metrics.csv")
    history = (PACKAGE / "package.md").read_text().split("## Baseline coverage")[0]
    updates = re.findall(r"\]\((\w+_impact.csv)\)", history)
    if not updates or len(updates) != len(set(updates)):
        raise ValueError("missing or repeated metric updates in package.md")
    for name in updates:
        change = rows(PACKAGE / name)
        if not change.keys() <= expected.keys():
            raise ValueError(f"unknown key in {name}")
        expected.update(change)
    actual = rows(replay / "metrics.csv")
    if expected.keys() != actual.keys():
        raise ValueError("metric rows changed")
    for key, row in expected.items():
        if actual[key] != row:
            raise ValueError(f"{key} expected {row}, found {actual[key]}")
    print(f"{len(expected)} metrics matched through {updates[-1]}")


if __name__ == "__main__":
    verify(Path(sys.argv[1]))
