"""Archive the approved USGS daily mean series with estimation flags."""

import csv
import datetime as dt
import json
import sys
import urllib.request
from pathlib import Path

URL = (
    "https://api.waterdata.usgs.gov/ogcapi/v0/collections/daily/items?"
    "monitoring_location_id=USGS-14139700&parameter_code=00060&statistic_id=00003"
    "&datetime=1980-01-01/2003-12-31&limit=10000&f=json"
)
with urllib.request.urlopen(URL, timeout=60) as f:
    data = json.load(f)
assert not any(r.get("rel") == "next" for r in data["links"])
rows = sorted((p["properties"] for p in data["features"]), key=lambda p: p["time"])
assert len(rows) == 8673
with (Path(sys.argv[1]) / "gauge.csv").open("w") as out:
    w = csv.writer(out, lineterminator="\n")
    w.writerow(["date", "mean_cfs", "estimated"])
    for j, p in enumerate(rows):
        assert p["time"] == (dt.date(1980, 1, 1) + dt.timedelta(days=j)).isoformat()
        assert p["unit_of_measure"] == "ft^3/s" and p["approval_status"] == "Approved"
        assert p["qualifier"] in (None, ["ESTIMATED"])
        assert float(p["value"]) >= 0
        w.writerow([p["time"], p["value"], int(bool(p["qualifier"]))])
