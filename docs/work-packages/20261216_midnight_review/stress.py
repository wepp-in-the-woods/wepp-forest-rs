"""Stress report handoffs on three synthetic years. Run from the repository root."""
import csv
from math import fsum
from pathlib import Path
import random
import sys

from review_data import run, stage


def rows(path):
    with path.open() as stream:
        for row in csv.DictReader(stream):
            yield {k: float(v) for k, v in row.items()}


def check(path):
    steps = list(rows(path / "sediment_steps.csv"))
    days = list(rows(path / "sediment_budget.csv"))
    assert len(steps) == 365 * 144 and len(days) == 365
    water, load = 0., 0.
    residuals, masses, deliveries = [], [], []
    for i, day in enumerate(days):
        assert day["day"] == i + 1 and day["opening_suspended_kg"] == load
        values = []
        for j, r in enumerate(steps[i*144:(i+1)*144], 1):
            assert (r["day"], r["end_s"]) == (i+1, 600*j)
            assert water == r["opening_m3"]
            residuals.append(water + r["supply_m3"] - 600 * r["mean_m3_s"] - r["closing_m3"])
            water = r["closing_m3"]
            values.extend(r[f"class{k}_kg"] for k in range(1, 6))
        deliveries.append(day["outlet_kg"] - fsum(values))
        masses.append(load + day["hills_kg"] + day["detached_kg"] + day["released_kg"]
                      - day["deposited_kg"] - day["outlet_kg"] - day["closing_suspended_kg"])
        load = day["closing_suspended_kg"]
    print("Maximum absolute interval water (m³), daily sediment and outlet class errors (kg)",
          *(max(map(abs, errors)) for errors in (residuals, masses, deliveries)))


def stress(root, binary):
    root.mkdir()
    for seed in (112233, 112234, 112235):
        rng = random.Random(seed)
        folder = root / str(seed)
        folder.mkdir()
        stage(folder, "midnight")
        path = folder / "p1.run.toml"
        deck = path.read_text().split("[[inputs.rain_events]]")[0]
        # One start after 22:30, one anywhere in the day. Uniform intensities
        # span 0.1 to 75 mm/h. These are synthetic stressors, not a climatology.
        for day in range(1, 366):
            for start in sorted([rng.randint(81000, 86399), rng.randint(1, 86360)]):
                duration = rng.randint(90, 5400)
                depth = rng.uniform(.1, 75) * duration / 3600
                deck += (f"\n[[inputs.rain_events]]\nstart_day = {day}\nstart_s = {start}\n"
                         f"duration_s = {duration}\ndepth_mm = {depth}\n")
        path.write_text(deck)
        run(binary, "hillslopes", folder / "output", "--write-pass", "1", path)
        run(binary, "watershed", folder / "pw0.run.toml", folder / "routed", "--threads", "1")
        print(seed)
        check(folder / "routed")


if __name__ == "__main__":
    stress(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
