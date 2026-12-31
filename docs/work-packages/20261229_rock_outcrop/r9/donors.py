"""Reproduce the short donor comparison with an empty or retained block cache."""

from datetime import date
import json
import math
from pathlib import Path
import sys

sys.path.insert(0, str(Path(sys.argv[1]).resolve()))
from wepppy.climates.era5_land import acquire

points = {
    "TVL": (38.8939, -119.9953),
    "midpoint": (38.85, -119.95),
    "node": (38.9, -120.0),
}
args = (
    Path(sys.argv[2]),
    "example-20261229",
    points,
    date(2020, 2, 28),
    date(2020, 3, 1),
)
samples, report = {}, {}
for mode in ("bilinear", "nearest"):
    samples[mode], report[mode] = acquire(*args, sampling=mode)
report["absolute_differences_c"] = {}
for name in points:
    a, b = [s[name]["t2m_k"].to_pylist() for s in samples.values()]
    assert len(a) == len(b) == 72
    errors = [abs(y - x) for x, y in zip(a, b, strict=True)]
    report["absolute_differences_c"][name] = dict(
        mean=math.fsum(errors) / len(errors), maximum=max(errors)
    )
print(json.dumps(report, indent=2))
