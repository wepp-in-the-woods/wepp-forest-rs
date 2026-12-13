"""Compare full-history free drainage to B2 observations by reported outlet state."""
import csv
from datetime import date, timedelta
from math import fsum
from pathlib import Path
import sys

forest, replay = map(Path, sys.argv[1:])
region = forest / "docs/work-packages/20261206_weppwq_measured_fields/regional/eastern-corn-belt"
with (region / "daily-targets.csv").open() as stream:
    targets = list(csv.DictReader(stream))
assert len(targets) == 1096
for mode in ("daily", "hourly"):
    with (replay / mode / "daily.csv").open() as stream:
        history = {date(2013 + int(r["simulation_year"]), 1, 1)
                   + timedelta(days=int(r["julian_day"])-1): r for r in csv.DictReader(stream)}
    assert len(history) == 1826
    pairs = []
    for row in targets:
        day = date.fromisoformat(row["date"])
        model = history[day]
        assert abs(float(row["precip_mm"]) - float(model["precipitation_mm"])) < 0.0051, day
        pairs.append((row["inferred_drain_state"], day, float(row["tile_mm"]), float(model["tile_mm"])))
    for group in ("open", "closed", "change", "all"):
        events = [r for r in pairs if group in ("all", r[0])]
        wet = [r for r in events if r[2] > 0]
        hits = sum(0.5 * obs <= sim <= 1.5 * obs for _, _, obs, sim in wet)
        low = sum(sim < 0.5 * obs for _, _, obs, sim in wet)
        print(mode, group, len(events), "observed and modeled mm",
              *(fsum(r[i] for r in events) for i in (2, 3)),
              "positive observed days, low, within, high", len(wet), low, hits, len(wet)-hits-low,
              "first difference", next(r[1:] for r in events if r[2] != r[3]),
              "peak", max(events, key=lambda r: abs(r[2]-r[3]))[1:])
