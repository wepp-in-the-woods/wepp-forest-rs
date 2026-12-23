"""Extract the Blackwood gauge record over the 1980–2025 climate overlap."""

import csv
import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
PRIOR = HERE.parent / "20261214_blackwood_hydrology"
SITE = "USGS-10336660"
BASE = "https://api.waterdata.usgs.gov/ogcapi/v1/collections"
CFS = 0.3048**3  # ft³/s to m³/s
SHORT_TON = 907.18474  # kg


def read(cache, file, collection, query):
    path = cache / (file + ".json")
    if not path.exists():
        url = f"{BASE}/{collection}/items?monitoring_location_id={SITE}&{query}&f=json"
        with urlopen(url, timeout=90) as response:
            path.write_bytes(response.read())
    page = json.loads(path.read_bytes())
    if any(link["rel"] == "next" for link in page["links"]):
        raise ValueError(f"More records available in {path}")
    for feature in page["features"]:
        record = feature["properties"]
        if record["monitoring_location_id"] != SITE:
            raise ValueError(record)
        yield record


def flags(r):
    return "|".join(r["qualifier"] or [])


def daily(cache, code, units, factor, end):
    series = {}
    for start, stop in [(1980, 1999), (2000, 2025)]:
        query = (
            f"parameter_code={code}&statistic_id=00003&"
            f"datetime={start}-01-01/{stop}-12-31&limit=10000"
        )
        for r in read(cache, f"{code}-{start}", "daily", query):
            day = date.fromisoformat(r["time"])
            value = float(r["value"]) * factor
            if (
                day in series
                or r["parameter_code"] != code
                or r["statistic_id"] != "00003"
                or r["unit_of_measure"] != units
                or r["approval_status"] != "Approved"
                or not 0 <= value < math.inf
            ):
                raise ValueError(r)
            series[day] = (value, flags(r))
    first = date(1980, 1, 1)
    if set(series) != {first + timedelta(i) for i in range((end - first).days + 1)}:
        raise ValueError(f"Check daily coverage for {code}")
    return series


def save(name, fields, rows):
    with (HERE / name).open("w") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(fields.split())
        writer.writerows(rows)


def main(cache):
    cache.mkdir(parents=True, exist_ok=True)
    flow = daily(cache, "00060", "ft^3/s", CFS, date(2025, 12, 31))
    load = daily(cache, "80155", "tons/day", SHORT_TON, date(1992, 9, 29))
    peaks = {}
    for r in read(cache, "peaks", "peaks", "limit=500"):
        wy = r["water_year"]
        if r["parameter_code"] != "00060" or not 1981 <= wy <= 2025:
            continue
        day = date.fromisoformat(r["time"])
        if (
            wy in peaks
            or wy != day.year + (day.month >= 10)
            or r["unit_of_measure"] != "ft^3/s"
        ):
            raise ValueError(r)
        peaks[wy] = (day, float(r["value"]) * CFS, flags(r))
    if set(peaks) != set(range(1981, 2026)):
        raise ValueError("Incomplete annual peaks")

    # Compare at the precision of the archived 12-significant-digit values.
    def check(value, prior):
        if float(format(value, ".12g")) != float(prior):
            raise ValueError((value, prior))

    with (PRIOR / "observed.csv").open() as f:
        for row in csv.DictReader(f):
            day = date.fromisoformat(row["date"])
            check(flow[day][0], row["q"])
            if row["sed"]:
                check(load[day][0], row["sed"])
    with (PRIOR / "observed_peaks.csv").open() as f:
        for row in csv.DictReader(f):
            day, value, _ = peaks[int(row["year"])]
            if str(day) != row["date"]:
                raise ValueError(row)
            check(value, row["obs_peak"])
    save(
        "daily.csv",
        "date mean_m3_s flow_flags suspended_kg_day load_flags",
        ((day, *flow[day], *load.get(day, ("", ""))) for day in sorted(flow)),
    )
    save(
        "peaks.csv",
        "water_year date peak_m3_s flags",
        ((y, *peaks[y]) for y in sorted(peaks)),
    )


if __name__ == "__main__":
    main(Path(sys.argv[1]))
