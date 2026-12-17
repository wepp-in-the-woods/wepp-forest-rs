"""Review the five retained histories, without aligning sparse reports by row."""
import csv
import subprocess
import sys
from pathlib import Path


def load(path, view, first_year, hill, reader):
    if view == "hbp":
        data = subprocess.check_output([reader, path, str(hill)], text=True)
    else:
        data = path.read_text()
    rows = {}
    for r in csv.DictReader(data.splitlines()):
        if view == "hbp":
            key = (int(r["year"]), int(r["julian"]), 0)
        elif view == "boundary":
            key = (int(r["year"]), int(r["day"]), 0)
        else:
            key = (first_year + int(r["simulation_year"]) - 1,
                   int(r["julian_day"]), int(r.get("ofe", 0)))
        assert key not in rows
        rows[key] = r
    return rows


def review(folder, hill, reader):
    with (folder / "old.boundary").open() as stream:
        first_year = int(next(csv.DictReader(stream))["year"])
    for view in ("daily", "element", "outlet", "boundary", "hbp"):
        a, b = (load(folder / f"{side}.{view}", view, first_year, hill, reader)
                for side in ("old", "new"))
        if view not in ("element", "outlet"):
            assert a.keys() == b.keys()
        changes = {k for k in a.keys() | b.keys() if a.get(k) != b.get(k)}
        if view == "boundary":
            dates, flux_changes = set(a), changes
        if not changes:
            print(view, "unchanged")
            continue
        first = min(changes)
        x, y = a.get(first, {}), b.get(first, {})
        print(view, len(changes), first,
              [(k, x.get(k), y.get(k)) for k in (x or y) if x.get(k) != y.get(k)])
        if view == "hbp":
            extra = changes - flux_changes
            print("changed padding", len(extra - dates), "other changed records",
                  len(extra & dates))
            print("additional fields", sorted({field for k in extra & dates
                                               for field in a[k] if a[k][field] != b[k][field]}))


if __name__ == "__main__":
    root, decoder = sys.argv[1:]
    for name, number in [("McCall", 25), ("McMinnville", 1), ("runs", 1),
                         ("corn-soybean-wheat-alfalfa-4yrs-consv-till", 2),
                         ("sprinkler-both", 2)]:
        print(name)
        review(Path(root) / name / "results", number, decoder)
