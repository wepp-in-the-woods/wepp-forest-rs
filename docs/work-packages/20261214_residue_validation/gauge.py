"""Get approved discharge readings in UTC, retaining the gauge flags."""

import itertools
import json
import sys
import time
import urllib.request
from pathlib import Path

import pandas as pd

dest = Path(sys.argv[1])
url = "https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items?monitoring_location_id=USGS-14139700&parameter_code=00060&limit=10000&f=json&datetime="
rows = []
dates = (
    pd.date_range("1995-01-01", "2003-10-01", freq="4MS")
    .union(pd.DatetimeIndex(["2003-10-01"]))
    .sort_values()
)
for a, b in itertools.pairwise(dates):
    path = dest / f"{a.date()}.json"
    if not path.exists():
        for k in range(4):
            try:
                with urllib.request.urlopen(
                    url + f"{a.date()}/{b.date()}", timeout=90
                ) as resp:
                    raw = resp.read()
                data = json.loads(raw)
                assert "features" in data
                path.write_bytes(raw)
                break
            except (OSError, ValueError):
                if k == 3:
                    raise
                time.sleep(2**k)
    data = json.loads(path.read_bytes())
    assert not any(r["rel"] == "next" for r in data["links"])
    print(a, len(data["features"]), flush=True)
    for x in data["features"]:
        p = x["properties"]
        assert (
            p["unit_of_measure"] == "ft^3/s"
            and p["monitoring_location_id"] == "USGS-14139700"
        )
        rows.append((p["time"], p["value"], p["approval_status"], str(p["qualifier"])))
df = (
    pd.DataFrame(rows, columns=["utc", "cfs", "status", "flag"])
    .drop_duplicates()
    .sort_values("utc")
)
assert df.utc.is_unique
print(df.groupby(["status", "flag"]).size())
df.to_csv(dest / "observations.csv", index=False)

base = "https://api.waterdata.usgs.gov/ogcapi/v1/collections/"
for endpoint, name in [
    *[
        (
            f"peaks/items?monitoring_location_id=USGS-{site}&limit=500&f=json",
            f"{site}-peaks.json",
        )
        for site in ["10336660", "14139800"]
    ],
    ("peaks/items?monitoring_location_id=USGS-14139700&limit=500&f=json", "peaks.json"),
    *[
        (
            f"daily/items?monitoring_location_id=USGS-{site}&parameter_code={param}&statistic_id=00003&datetime=1980-01-01/1992-12-31&limit=10000&f=json",
            f"{site}-{param}.json",
        )
        for site in ["10336660", "14139800"]
        for param in ["80155", "00060"]
    ],
]:
    path = dest / name
    if not path.exists():
        with urllib.request.urlopen(base + endpoint, timeout=90) as resp:
            data = json.load(resp)
        path.write_text(json.dumps(data))
    data = json.loads(path.read_text())
    assert data["features"] and not any(r["rel"] == "next" for r in data["links"])
