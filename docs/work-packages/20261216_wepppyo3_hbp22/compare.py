"""Compare both public Python reports with the Rust decoder on identical HBP bytes."""

import argparse
import calendar
import csv
import datetime as dt
import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

import pyarrow.parquet as pq

# Expected schema minor and relative file. Keep the original H{id}.hbp names.
CASES = [
    (0, "tile-daily/H2.hbp"),
    (1, "hourly/H1.hbp"),
    (1, "sources/H1.hbp"),
    (2, "routed/midnight/output/H1.hbp"),
    (2, "wq/cases/annual/harvest/H1.hbp"),
    (2, "wq/cases/multi/late/H11.hbp"),
    (2, "calendar/stop/output/H1.hbp"),
    (2, "calendar/full/output/H1.hbp"),
    (2, "tile-hourly/H2.hbp"),
    (2, "groundwater/H1.hbp"),
]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reference(root, path):
    data = subprocess.check_output([root / "reference", path, path.stem[1:]], text=True)
    rows = []
    for record in csv.DictReader(data.splitlines()):
        year, day = int(record["year"]), int(record["julian"])
        if day == 366 and not calendar.isleap(year):
            if record["event"] != "NO EVENT":
                raise ValueError((path, year, "invalid padding"))
            continue
        date = dt.date(year, 1, 1) + dt.timedelta(days=day - 1)
        if not rows:
            start = dt.date(year, 1, 1)
        if (date - start).days != len(rows):
            raise ValueError((path, date, "nonconsecutive reference"))
        event = record.pop("event")
        row = {k: float(v) for k, v in record.items()}
        row.update(event=event, sim_day_index=len(rows) + 1, month=date.month,
                   day_of_month=date.day, water_year=year + (date.month >= 10))
        rows.append(row)
    if not rows:
        raise ValueError(f"{path} has no physical days")
    return rows


def compare(reader, path, rows, reject, family):
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / "H.pass.parquet"
        reports = {}
        for name, call in [
            ("columns", lambda: reader.hillslope_pass_to_columns(str(path), 1, 0, pass_family=family)),
            ("parquet", lambda: reader.hillslope_pass_files_to_parquet(
                [str(path)], str(dest), 1, 0, pass_family=family)),
        ]:
            try:
                result = call()
            except ValueError as error:
                if reject and "unsupported schema minor" in str(error):
                    continue
                raise
            if reject:
                raise ValueError(f"{name} unexpectedly accepted {path}")
            if name == "columns":
                reports[name] = result
            else:
                table = pq.read_table(dest)
                reports[name] = table.to_pydict()
        if reject:
            return
        for name, columns in reports.items():
            if any(len(values) != len(rows) for values in columns.values()):
                raise ValueError((path, name, "expected rows", len(rows)))
            for i, row in enumerate(rows):
                for field, expected in row.items():
                    actual = columns[field][i]
                    if actual != expected:
                        raise ValueError((path, name, i + 1, field, actual, expected))
        if reports["columns"] != reports["parquet"]:
            raise ValueError((path, family, "Python columns and Parquet differ"))
        return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures", type=Path)
    parser.add_argument("package_root", type=Path, help="directory containing wepppyo3/")
    parser.add_argument("--expect-rejection", action="store_true",
                        help="require the original 2.2 failure on both APIs")
    args = parser.parse_args()
    root = args.fixtures.resolve()
    package = args.package_root.resolve()
    sys.path.insert(0, str(package))
    from wepppyo3 import wepp_interchange as reader

    extension = Path(reader.wepp_interchange_rust.__file__).resolve()
    if not extension.is_relative_to(package):
        raise ValueError(f"unexpected extension {extension}")
    print("Python", sys.version.split()[0], "extension", extension, digest(extension))
    print("Rust", (root / "producer").read_text().strip())
    schema = stopped = None
    total = interval = 0
    for minor, name in CASES:
        path = root / name
        with path.open("rb") as stream:
            if stream.read(12) != b"WFPHBP01" + bytes([2, 0, minor, 0]):
                raise ValueError(f"{name} expected HBP 2.{minor}")
        rows = reference(root, path)
        if name.startswith("tile-") and not any(r["drrunv"] > 0 for r in rows):
            raise ValueError("tile control has no drainage")
        if name.startswith("groundwater/") and not any(
                r["event"] == "EVENT" and r["gwbfv"] > r["gwdsv"] > 0 for r in rows):
            raise ValueError("groundwater control needs distinct nonzero EVENT volumes")
        reject = args.expect_rejection and minor == 2
        total += len(rows)
        if minor == 2:
            interval += len(rows)
        auto = compare(reader, path, rows, reject, "auto")
        explicit = compare(reader, path, rows, reject, "hbp")
        if not reject:
            if schema is None:
                schema = auto.schema  # Daily 2.0 control, including existing unit metadata.
            if not auto.schema.equals(schema, check_metadata=True) or not auto.equals(
                    explicit, check_metadata=True):
                raise ValueError((name, "schema or family selection differs"))
            if name.startswith("calendar/stop/"):
                stopped = auto
            if name.startswith("calendar/full/"):
                if stopped is None or stopped.num_rows != 731 or auto.num_rows != 1096:
                    raise ValueError("expected stopped and full calendar controls")
                if not auto.slice(0, 731).equals(stopped, check_metadata=True):
                    raise ValueError("stopped history differs from full prefix")
        print(name, digest(path), len(rows), "days", "both rejected 2.2" if reject else "both match")

    if (total, interval) != (10590, 6574):
        raise ValueError(("unexpected physical row counts", total, interval))
    print(total, "physical rows,", interval, "HBP 2.2 rows, auto and explicit hbp")


if __name__ == "__main__":
    main()
