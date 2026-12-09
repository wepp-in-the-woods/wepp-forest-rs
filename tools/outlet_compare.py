"""Compare Forest printed channel series on their native keys and precision."""
import csv
from datetime import date
from math import floor, isfinite, log10


def series(path, kind):
    rows = {}
    for line in path.read_text().splitlines():
        fields = line.split()
        if not fields or not fields[0].isdigit():
            continue
        if kind == "event":
            day, month, year = map(int, fields[:3])
            ordinal = date(year, month, day).timetuple().tm_yday
            key = year, ordinal, int(fields[-1])
            values = fields[4:7]
        else:
            key = tuple(map(int, fields[:4]))
            if kind == "timestep":
                key += (int(float(fields[4])),)
                values = fields[5:]
            else:
                values = fields[4:]
        expected = {"event": 3, "daily": 6, "timestep": 1}[kind]
        row = tuple(map(float, values))
        if len(row) != expected or key in rows or not all(map(isfinite, row)):
            raise ValueError(f"{path} invalid or repeated row {line}")
        rows[key] = row
    return rows


def compare(reference, candidate, rust=False):
    for kind, name in [("daily", "runs/chanwb.out"), ("timestep", "runs/chan.out"),
                       ("event", "output/ebe_pw0.txt")]:
        a = series(reference/name, kind)
        if rust and kind == "event":
            b = {}
            with (candidate/"routed/water_events.csv").open() as stream:
                for row in csv.DictReader(stream):
                    key = tuple(int(row[k]) for k in ("year", "day", "element"))
                    values = tuple(float(row[k]) for k in ("volume_m3", "peak_m3_s", "outlet_sediment_kg"))
                    if key in b or not all(map(isfinite, values)):
                        raise ValueError(f"invalid Rust event {key}")
                    b[key] = values
        else:
            path = candidate/"routed"/name.split("/")[-1] if rust else candidate/name
            b = series(path, kind)
        if not a or (kind != "timestep" and len(a) != 1095):
            raise ValueError(f"incomplete reference {name}")
        keys = sorted(a.keys() & b.keys())
        if kind != "timestep" and a.keys() != b.keys():
            raise ValueError(f"incomplete candidate history {name}")
        if not keys:
            raise ValueError(f"no common observations {name}")
        print(candidate.name, kind, "rows", len(b), "missing/extra",
              len(a.keys()-b.keys()), len(b.keys()-a.keys()))
        for i in range(len(a[keys[0]])):
            worst = max(keys, key=lambda k: abs(a[k][i]-b[k][i]))
            def tolerance(value):
                if kind == "event" and i == 1:
                    return 0.000005
                if kind == "timestep" and value:
                    return 0.5 * 10**(floor(log10(abs(value))) - 2)
                return 0.005 if kind != "timestep" else 0.
            first = next((k for k in keys if abs(a[k][i]-b[k][i]) >
                          tolerance(a[k][i])+1e-12), None)
            print("column", i, "max abs", abs(a[worst][i]-b[worst][i]), worst,
                  "first beyond print rounding", (first, a[first][i], b[first][i]) if first else None)
        if kind == "daily":
            print("sum of daily outflows m3", sum(row[1] for row in b.values()),
                  "day 2 outflow/storage", b[1, 2, 4, 1][1:3])
        if kind == "event" and "sediment" in candidate.name:
            event = b[3, 153, 4]
            print("year 3/day 153 outlet volume/peak/mass", event)
            if abs(event[2]-1102.57) > 0.25 or abs(event[1]-0.03587) > 0.001:
                raise ValueError(f"lost or mistimed P23 outlet event {event}")
        if kind == "timestep":
            for label, rows in [("Forest", a), ("candidate", b)]:
                peak = max(sorted(rows), key=rows.get)
                print(label, "first printed peak", peak, rows[peak])


def compare_rust(reference, candidate):
    compare(reference, candidate, rust=True)
