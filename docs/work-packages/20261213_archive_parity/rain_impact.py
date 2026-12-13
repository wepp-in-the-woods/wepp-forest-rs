"""Compare two complete archive passes and emit replacement metrics for affected IDs."""

import csv
import filecmp
import sys
from pathlib import Path


def changed(before, after, pattern):
    (left,) = before.glob(pattern)
    (right,) = after.glob(pattern)
    return not filecmp.cmp(left, right, shallow=False)


def main(before, after):
    if (before / "status.csv").read_bytes() != (after / "status.csv").read_bytes():
        raise ValueError("Completion status changed")
    differences = set()
    seen = set()
    with (before / "status.csv").open() as stream:
        for row in csv.DictReader(stream):
            if row["forest"] != "ok" or row["rust"] != "ok":
                continue
            i = row["id"]
            if i in seen:
                raise ValueError(f"Duplicate pair {i}")
            seen.add(i)
            folder = Path(i)
            if (before / folder / "water").exists():
                folder /= "water"
            for pattern in (
                "forest/output/*.wat.dat",
                "forest/output/*.element.dat",
                "rust/daily.csv",
            ):
                if changed(before / folder, after / folder, pattern):
                    print(i, pattern, file=sys.stderr)
                    differences.add(i)
    if len(seen) != 1672:
        raise ValueError(f"Expected 1672 pairs, got {len(seen)}")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    with (before / "metrics.csv").open() as old, (after / "metrics.csv").open() as new:
        for line, (a, b) in enumerate(
            zip(csv.reader(old), csv.reader(new), strict=True)
        ):
            if a[:3] != b[:3] or (a != b and a[0] not in differences):
                raise ValueError((a, b))
            if not line or a[0] in differences:
                writer.writerow(b)


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
