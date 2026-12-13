"""Compare daily printed export before and after the channel unit correction."""
import argparse
import csv
from datetime import date, timedelta
from math import fsum
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "20261212_watershed_validation"))
from compare import PROJECTS, compare, digest, rows, table, variant


def impact(parent, fixed, project):
    inventory, gaps, checks = [], [], []
    series = {"forest": [], "rust": []}
    for work, factor in [(parent, 2.2064), (fixed, 2.2046)]:
        # Validate daily keys in both models and check the full history.
        compare(work, project, inventory, gaps, checks, head_lb_per_kg=factor)
        base = work / ("new-" + variant(project))
        native = work / ("f-" + variant(project))
        for folder in [base / "release", native / "runs"]:
            for name in ["chanwb.out", "chan.out"]:
                path = folder / name
                if rows(path) != rows(parent / path.relative_to(work)):
                    raise ValueError(f"water or peak changed in {path}")
        if digest(base / "side.csv") != digest(parent / base.name / "side.csv"):
            raise ValueError(f"lateral supply changed in {project}")
        series["forest"].append([float(r[6]) for r in rows(native / "output/ebe_pw0.txt")])
        with (base / "release/water_events.csv").open() as stream:
            series["rust"].append([round(float(r["outlet_sediment_kg"]), 2)
                                   for r in csv.DictReader(stream)])
    if inventory[0] != inventory[1]:
        raise ValueError(f"input manifests differ in {project}")
    start = date(inventory[0][5], 1, 1)
    for model, (before, after) in series.items():
        delta = [round(b - a, 2) for a, b in zip(before, after, strict=True)]
        i = max(range(len(delta)), key=lambda j: abs(delta[j]))
        day = start + timedelta(days=i)
        yield [project, model, len(delta), sum(v != 0 for v in delta), fsum(before),
               fsum(after), fsum(delta), day.year, day.timetuple().tm_yday,
               before[i], after[i], delta[i]]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("parent", "fixed", "reports"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    records = [row for project in PROJECTS for row in impact(args.parent, args.fixed, project)]
    args.reports.mkdir(parents=True, exist_ok=True)
    table(args.reports, "impact.csv",
          "project model days changed parent_kg fixed_kg delta_kg peak_year julian_day "
          "parent_day_kg fixed_day_kg signed_at_max_abs_kg", records)
