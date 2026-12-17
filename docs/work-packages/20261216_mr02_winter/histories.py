"""Read the retained compare-ownership.sh directory. Emit matched daily extrema."""

import csv
import math
import sys
from pathlib import Path


def read(path):
    with path.open() as stream:
        return list(csv.DictReader(stream))


def summarize(name, receiver, series, fields):
    for field in fields:
        pairs = [(key, float(a[field]), float(b[field])) for key, a, b in series]
        assert all(math.isfinite(a + b) for _, a, b in pairs)
        first = next((str(key) for key, x, y in pairs if x != y), "")
        key, x, y = max(pairs, key=lambda row: abs(row[1] - row[2]))
        a, b = ([p[i] for p in pairs] for i in (1, 2))
        aggregate = "total"
        if field in ("soil_water_total_mm", "snow_water_mm"):
            aggregate = "closing"
        elif field == "peak_mm_h":
            aggregate = "peak"
        summary = {"closing": lambda r: r[-1], "peak": max, "total": math.fsum}[aggregate]
        fmt = lambda v: format(v, ".10g")
        output.writerow([name, receiver, len(series), field, first, key if first else "",
                         fmt(x), fmt(y), fmt(y - x), aggregate, fmt(summary(a)), fmt(summary(b))])


output = csv.writer(sys.stdout, lineterminator="\n")
output.writerow(["history", "receiver", "days", "quantity", "first_change", "max_abs_change",
                 "parent", "revised", "difference", "aggregate", "parent_summary", "revised_summary"])
for folder, name in [("McCall", "McCall"), ("McMinnville", "road"), ("runs", "SI"),
                     ("corn-soybean-wheat-alfalfa-4yrs-consv-till", "rotation"),
                     ("sprinkler-both", "sprinkler")]:
    root = Path(sys.argv[1]) / folder / "results"
    boundary = [read(root / f"{v}.boundary") for v in ("old", "new")]
    base = int(boundary[0][0]["year"])

    def match(rows, daily):
        result = {}
        for r in rows:
            if daily:
                year = base + int(r["simulation_year"]) - 1
                key = (r["ofe"], f'{year}/{r["julian_day"]}')
            else:
                key = ("outlet", f'{r["year"]}/{r["day"]}')
            assert key not in result
            result[key] = r
        return result

    for daily in (True, False):
        data = [read(root / f"{v}.daily") for v in ("old", "new")] if daily else boundary
        old, new = (match(rows, daily) for rows in data)
        assert old.keys() == new.keys()
        for ofe in sorted({key[0] for key in old}):
            series = [(k[1], old[k], new[k]) for k in old if k[0] == ofe]
            assert len(series) == len(boundary[0])
            if daily:
                # These histories have no omitted trace. Check the opening
                # snow, actual arrivals, irrigation, release and closing snow.
                snow = 0
                for date, _, r in series:
                    supply = snow + float(r["precipitation_mm"]) + float(r.get("irrigation_mm", 0))
                    snow = float(r["snow_water_mm"])
                    delta = supply - snow - float(r["liquid_input_mm"])
                    assert abs(delta) <= 8 * 24 * 2**-23 * supply, (name, ofe, date, delta)
                fields = [k for k in data[0][0] if k.endswith(("_mm", "_kg_m", "_mm_h"))]
            else:
                fields = ["surface_m3", "lateral_m3", "baseflow_m3", "sediment_kg"]
            summarize(name, ofe, series, fields)
