"""Recalculate daily skill and event classifications from the exported files."""

import csv
import math
import statistics
import sys
from pathlib import Path

path = Path(sys.argv[1])


def rows(name):
    with (path / (name + ".csv")).open() as stream:
        return list(csv.DictReader(stream))


daily = {r["date"]: r for r in rows("daily")}
assert len(daily) == 4749
for record in rows("scores"):
    name = record["name"]
    lo, hi = (
        ("1982-01-01", "1985-12-31")
        if record["period"] == "fit"
        else ("1986-01-01", "1992-09-29")
    )
    sample = [r for d, r in daily.items() if lo <= d <= hi]
    x = [float(r[name + "_q"]) for r in sample]
    y = [float(r["obs_q"]) for r in sample]
    assert len(sample) == int(record["days"])
    ratio = sum(x) / sum(y)
    kge = 1 - math.dist(
        [1, 1, 1],
        [
            ratio,
            statistics.stdev(x) / statistics.stdev(y),
            statistics.correlation(x, y),
        ],
    )
    nse = 1 - sum((a - b) ** 2 for a, b in zip(x, y, strict=True)) / (
        statistics.variance(y) * (len(y) - 1)
    )
    for metric, expected in [
        ("kge", kge),
        ("nse", nse),
        ("bias_pct", 100 * (ratio - 1)),
    ]:
        assert math.isclose(float(record[metric]), expected, rel_tol=1e-9)

events = rows("events")
assert len(events) == 6 * 36
for e in events:
    days = [r for d, r in daily.items() if e["start"] <= d <= e["end"]]
    sim = sum(float(r[e["name"] + "_sed"]) for r in days)
    obs = sum(float(r["obs_sed"]) for r in days)
    assert math.isclose(sim, float(e["modeled_kg"]))
    assert math.isclose(obs, float(e["obs_kg"]))
    assert (0.5 * obs <= sim <= 1.5 * obs) == (e["hit"] == "True")
print("Verified 12 daily score rows and 216 event comparisons.")
