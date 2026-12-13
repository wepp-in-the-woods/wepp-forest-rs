"""Compare Mallorca element 81 on every day, including the 18/269 event."""
import argparse
import csv
from datetime import date, timedelta
from math import fsum, isfinite
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "20261212_watershed_validation"))
from peak_series import comparison, rows
from replay import digest

PROJECT = "declassified-ruse"
START = date(1, 1, 1)
STOP = date(31, 1, 1)
EVENT = (date(18, 1, 1) - START).days + 268


def check(path):
    base = path / ("new-" + PROJECT)
    native = path / ("f-" + PROJECT)
    rust = base / "release"
    report = comparison(rust, native, START, STOP, 81, 23)
    ebe = rows(native / "output/ebe_pw0.txt")
    with (rust / "water_events.csv").open() as stream:
        events = list(csv.DictReader(stream))
    balances = []
    for row in events:
        inlet, gain, loss, export = [float(row[name]) for name in
            ("inlet_sediment_kg", "detached_kg", "deposited_kg", "outlet_sediment_kg")]
        if not all(isfinite(v) and v >= 0 for v in (inlet, gain, loss, export)):
            raise ValueError(f"invalid sediment in {path}")
        balances.append(inlet + gain - loss - export)
    event = events[EVENT]
    values = [event[name] for name in ("inlet_sediment_kg", "detached_kg", "deposited_kg",
                                       "outlet_sediment_kg")]
    water = [rows(p / "chanwb.out") for p in (native / "runs", rust)]
    for metric in ("outflow_m3", "daily_export_kg"):
        if report[metric]["worst_date"] != str(START + timedelta(days=EVENT)):
            raise ValueError(f"peak difference moved for {metric}")
    if max(range(len(balances)), key=lambda i: abs(balances[i])) != EVENT:
        raise ValueError("peak residual moved")
    mass = report["daily_export_kg"]
    return [path.name, digest(base / "hills.sha256"), digest(base / "inputs.sha256"),
            report["days"], event["year"], event["day"], event["element"],
            *(data[EVENT][5] for data in water), *(round(fsum(float(r[5]) for r in data), 2)
                                                   for data in water),
            ebe[EVENT][6], f'{mass["rust"]:.2f}', round(abs(mass["rust"] - mass["forest"]), 2),
            report["forest_printed_export_kg"], report["rust_printed_export_kg"],
            mass["differing"], *values, balances[EVENT], fsum(balances)]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    records = [check(args.root / lane) for lane in ("before", "mass", "final")]
    if len({r[1] for r in records}) != 1 or records[0][2] != records[1][2]:
        raise ValueError("source decks or mass-only inputs changed")
    writer = csv.writer(sys.stdout, lineterminator="\n")
    writer.writerow(("lane hills_sha256 inputs_sha256 days year julian_day element "
                     "forest_m3 rust_m3 forest_total_m3 rust_total_m3 "
                     "forest_kg rust_kg abs_gap_kg forest_total_kg rust_total_kg differing_days "
                     "rust_inlet_kg rust_detached_kg rust_deposited_kg rust_raw_kg "
                     "rust_residual_kg rust_total_residual_kg").split())
    writer.writerows(records)
