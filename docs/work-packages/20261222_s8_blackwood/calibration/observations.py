"""Get USGS 10336660 streamflow in seven-day windows, keeping the actual sampling times.

From the study folder run
    python3 observations.py windows.csv destination --fetch
    python3 observations.py windows.csv destination
The first input is a CSV with a date column containing the ranked center dates.
--fetch only populates missing files in destination/continuous. Omit to replay offline.
"""

import argparse
import csv
import datetime as dt
import hashlib
import itertools
import json
import math
import time
from collections import Counter
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

PST = dt.timezone(dt.timedelta(hours=-8))
DAY = dt.timedelta(days=1)
BASE = "https://api.waterdata.usgs.gov/ogcapi/v1/collections/continuous/items"
SITE = "USGS-10336660"
CFS = 0.3048**3


def source(center):
    start, stop = center - 3 * DAY, center + 5 * DAY
    return (
        f"{BASE}?monitoring_location_id={SITE}&parameter_code=00060"
        f"&datetime={start}/{stop}&limit=10000&f=json"
    )


def capture(folder, center, fetch):
    path = folder / f"{center}.json"
    url = source(center)
    if fetch and not path.exists():
        for attempt in range(4):
            try:
                with urlopen(url, timeout=60) as response:
                    body = response.read()
                if json.loads(body)["type"] != "FeatureCollection":
                    raise ValueError(f"Unexpected USGS response for {center}")
                path.write_bytes(body)
                print(center, len(body), flush=True)
                time.sleep(0.25)
                break
            except (URLError, TimeoutError, json.JSONDecodeError):
                if attempt == 3:
                    raise
                time.sleep(2 ** (attempt + 1))
    body = path.read_bytes()
    data = json.loads(body)
    if data["type"] != "FeatureCollection" or any(
        link.get("rel") == "next" for link in data["links"]
    ):
        raise ValueError(f"Incomplete USGS response for {center}")
    if len(data["features"]) >= 10000:
        raise ValueError(f"Query limit reached for {center}")
    return data, hashlib.sha256(body).hexdigest()


def centers(path):
    with path.open(newline="") as f:
        dates = [dt.date.fromisoformat(r["date"]) for r in csv.DictReader(f)]
    if len(set(dates)) != len(dates):
        raise ValueError("Duplicate event dates")
    return dates


def records(data, center):
    start = dt.datetime.combine(center - 3 * DAY, dt.time())
    stop = start + 7 * DAY
    expected = (SITE, "00060", "00011", "ft^3/s", "Approved")
    if data["numberReturned"] != len(data["features"]):
        raise ValueError(f"Count mismatch for {center}")
    values, streams = {}, set()
    for feature in data["features"]:
        p = feature["properties"]
        fields = (
            "monitoring_location_id",
            "parameter_code",
            "statistic_id",
            "unit_of_measure",
            "approval_status",
        )
        if tuple(p[k] for k in fields) != expected:
            raise ValueError(f"Unexpected observation {p}")
        utc = dt.datetime.fromisoformat(p["time"])
        if utc.utcoffset() != dt.timedelta(0):
            raise ValueError(f"Expected UTC time in USGS response {utc}")
        t = utc.astimezone(PST).replace(tzinfo=None)
        streams.add(p["time_series_id"])
        q = float(p["value"]) * CFS
        if not math.isfinite(q) or q < 0 or t in values:
            raise ValueError(f"Invalid or duplicate sample {t} {q}")
        if start <= t < stop:
            values[t] = (q, p["qualifier"] or [])
    if len(streams) > 1:
        raise ValueError(f"Multiple series for {center}")
    return start, values, next(iter(streams), "")


def coverage(center, start, values):
    # Use a common 15-minute grid only for an availability count. Preserve all observations.
    quarter = dt.timedelta(minutes=15)
    grid = {start + k * quarter for k in range(7 * 96)}
    central = {t for t in grid if t.date() == center}
    ts = sorted(values)
    counts = Counter(q for _, flags in values.values() for q in flags)
    covered = grid.intersection(ts)
    gaps = sorted(grid - covered)
    intervals = Counter((b - a).total_seconds() / 60 for a, b in itertools.pairwise(ts))
    return {
        "event": center,
        "samples": len(ts),
        "first": ts[0] if ts else "",
        "last": ts[-1] if ts else "",
        "quarter_hours": len(covered),
        "missing_quarter_hours": len(gaps),
        "center_quarter_hours": len(central & covered),
        "extra_samples": len(ts) - len(covered),
        "max_internal_spacing_min": max(intervals) if intervals else "",
        "spacing_min_counts": "|".join(
            f"{m:g}:{n}" for m, n in sorted(intervals.items())
        ),
        "first_missing": gaps[0] if gaps else "",
        "last_missing": gaps[-1] if gaps else "",
        "approved": len(ts),
        "qualified": sum(bool(f) for _, f in values.values()),
        "estimated": counts["ESTIMATED"],
        "revised": counts["REVISED"],
        "ice": counts["ICE"],
        "equipment": counts["EQUIP"],
        "forced": counts["FORCEINTERPOLATION"],
    }


def export(path, rows, fields=None):
    with path.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields or list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("centers", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    out = args.destination
    cache = out / "continuous"
    cache.mkdir(exist_ok=True, parents=True)
    observations, windows, sources = [], [], []
    for center in centers(args.centers):
        data, digest = capture(cache, center, args.fetch)
        start, values, stream = records(data, center)
        sources.append(
            {
                "event": center,
                "url": source(center),
                "sha256": digest,
                "time_series_id": stream,
                "returned": data["numberReturned"],
                "retrieved": data["timeStamp"],
            }
        )
        windows.append(coverage(center, start, values))
        for t, (q, flags) in sorted(values.items()):
            observations.append(
                {"time": t, "q": q, "qualifiers": "|".join(flags), "event": center}
            )
    export(out / "observations.csv", observations, ["time", "q", "qualifiers", "event"])
    export(out / "coverage.csv", windows)
    export(out / "observation_sources.csv", sources)
    for n in [20, 50, len(windows)]:
        print(
            "top",
            n,
            "available",
            sum(r["samples"] > 0 for r in windows[:n]),
            "full grid",
            sum(r["quarter_hours"] == 672 for r in windows[:n]),
            "center full",
            sum(r["center_quarter_hours"] == 96 for r in windows[:n]),
            "any center",
            sum(r["center_quarter_hours"] > 0 for r in windows[:n]),
        )
        for key in (
            "samples",
            "quarter_hours",
            "extra_samples",
            "approved",
            "qualified",
            "estimated",
            "revised",
            "ice",
            "equipment",
            "forced",
        ):
            print(key, sum(r[key] for r in windows[:n]))


if __name__ == "__main__":
    main()
