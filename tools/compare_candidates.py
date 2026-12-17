"""Compare release builds by date, including zero-flow days and residuals."""
import argparse
import json
import math
from pathlib import Path

from release_candidate import TARGETS, digest, records


def compare(root):
    reference = {}
    identity = None
    print("## WEPP-Forest native comparisons\n")
    print(f"Absolute differences from `{TARGETS[0]}` use the column units.\n")
    print("| Target | Record | Quantity | Largest daily difference | Year/day | Difference in sums |")
    print("| --- | --- | --- | ---: | --- | ---: |")
    changed = False
    for target in TARGETS:
        folder = root / ("candidate-" + target)
        data = json.loads((folder / "qualification.json").read_text())
        key = tuple(data[k] for k in ("source_commit", "package_version", "release_tag", "rustc"))
        if data["target"] != target or (identity and key != identity):
            raise ValueError(f"mixed builds for {target}")
        identity = key
        archive = folder / data["archive"]
        if (folder / "SHA256SUMS").read_text().split() != [digest(archive), archive.name]:
            raise ValueError(f"archive hash mismatch for {target}")
        for report, length in (("daily", 1095), ("budget", 365), ("events", 365), ("water", 365)):
            rows = records(folder / (report + ".csv"), length)
            baseline = reference.setdefault(report, rows)
            if any(r.keys() != b.keys() for r, b in zip(rows, baseline, strict=True)):
                raise ValueError(f"incompatible {report} columns")
            if rows == baseline:
                print(f"| {target} | {report} | all | 0 | — | 0 |")
                continue
            for column in rows[0]:
                delta = [a[column] - b[column] for a, b in zip(rows, baseline, strict=True)]
                largest = max(map(abs, delta))
                if largest:
                    changed = True
                    row = rows[next(i for i, x in enumerate(delta) if abs(x) == largest)]
                    year = row.get("year", row.get("simulation_year", row.get("Year")))
                    day = row.get("day", row.get("julian_day", row.get("Day")))
                    print(f"| {target} | {report} | {column} | {largest} | {year:g}/{day:g} | {abs(math.fsum(delta))} |")
    if changed:
        raise SystemExit("Review numerical differences before finalizing these candidates.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    compare(parser.parse_args().root)
