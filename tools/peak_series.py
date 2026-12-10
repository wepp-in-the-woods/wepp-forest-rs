"""Compare complete daily outlet peak, water balance, and sediment histories."""
import csv
from datetime import timedelta


def rows(path):
    with path.open() as stream:
        return [parts for line in stream if (parts := line.split()) and parts[0].isdigit()]


def comparison(rust, native, start, stop, element, channel, *, prefix_days=None):
    days = (stop - start).days
    compared = days if prefix_days is None else prefix_days
    if not 0 < compared <= days:
        raise ValueError("invalid comparison period")
    report = {}
    for name, fields in [("chan.out", ("peak_time_s", "peak_m3_s")),
                         ("chanwb.out", ("inflow_m3", "outflow_m3", "storage_m3",
                                         "baseflow_m3", "loss_m3", "balance_m3"))]:
        actual, expected = rows(rust / name), rows(native / "runs" / name)
        if len(expected) != days or len(actual) != compared:
            raise ValueError(f"incomplete {name}")
        expected = expected[:compared]
        for n, (left, right) in enumerate(zip(actual, expected, strict=True)):
            when = start + timedelta(days=n)
            key = [str(when.year), str(when.timetuple().tm_yday), str(element), str(channel)]
            if left[:4] != key or right[:4] != key:
                raise ValueError(f"{name} key mismatch at {when}")
        for col, field in enumerate(fields, 4):
            deltas = [abs(float(a[col]) - float(b[col])) for a, b in zip(actual, expected)]
            idx = deltas.index(max(deltas))
            report[field] = dict(differing=sum(v != 0 for v in deltas),
                                 worst_date=str(start + timedelta(days=idx)),
                                 rust=float(actual[idx][col]), forest=float(expected[idx][col]))
            if field == "balance_m3":
                report[field]["sum"] = [sum(float(row[col]) for row in side)
                                        for side in (actual, expected)]
    native_events = rows(native / "output/ebe_pw0.txt")
    with (rust / "water_events.csv").open() as stream:
        actual = list(csv.DictReader(stream))
    if len(actual) != compared or len(native_events) != days:
        raise ValueError("incomplete sediment series")
    native_events = native_events[:compared]
    for n, (event, ref) in enumerate(zip(actual, native_events, strict=True)):
        when = start + timedelta(days=n)
        if (event["year"], event["day"], event["element"]) != (
                str(when.year), str(when.timetuple().tm_yday), str(element)) or (
                int(ref[2]) + start.year - 1, int(ref[1]), int(ref[0]), int(ref[-1])) != (
                when.year, when.month, when.day, element):
            raise ValueError(f"outlet keys differ at {when}")
    export = [float(row["outlet_sediment_kg"]) for row in actual]
    report.update(days=len(actual), raw_export_kg=sum(export),
                  rust_printed_export_kg=round(sum(round(mass, 2) for mass in export), 2),
                  forest_printed_export_kg=round(sum(float(row[6]) for row in native_events), 2))
    printed = [round(v, 2) for v in export]
    expected = [float(row[6]) for row in native_events]
    gaps = [abs(a - b) for a, b in zip(printed, expected)]
    i = gaps.index(max(gaps))
    report["daily_export_kg"] = dict(differing=sum(gap > 0 for gap in gaps),
        worst_date=str(start + timedelta(days=i)), rust=printed[i], forest=expected[i])
    report["gross_exchange_kg"] = {name: sum(float(row[name]) for row in actual)
                                   for name in ("detached_kg", "deposited_kg")}
    report["positive_export_days"] = [sum(v > 0 for v in series) for series in (printed, expected)]
    return report
