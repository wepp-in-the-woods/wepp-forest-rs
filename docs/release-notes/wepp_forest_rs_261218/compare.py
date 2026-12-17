"""Manual twelve-history comparison used in the 1.2.0 report. Run from the repository root."""

import argparse
import csv
import hashlib
import math
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path.cwd() / "tools"))
import stage_hillslope as stage
import convert_run

IDS = (389, 392, 488, 601, 746, 748, 1338, 1479, 1487, 1489, 1491, 1596)
FOREST = "b11c94d8ba19deb941e4221977c4ec3437f41f612a2b816beacaca1b15563292"


def write(path, rows):
    with path.open("w") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def simulate(i, row, bins, root):
    home = root / str(i)
    native = stage.stage(row, home)
    control = convert_run.stage_control(native)
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    with native.open() as stdin, (home / "forest.log").open("w") as f:
        subprocess.run(
            [bins[0]],
            cwd=native.parent,
            env=env,
            stdin=stdin,
            stdout=f,
            stderr=f,
            check=True,
        )
    if (
        "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY"
        not in (home / "forest.log").read_text()
    ):
        raise ValueError(f"incomplete Fortran history {i}")
    for exe, name in zip(bins[1:], ("v100", "v111", "v120"), strict=True):
        with (
            (home / (name + ".csv")).open("w") as out,
            (home / (name + ".log")).open("w") as err,
        ):
            subprocess.run(
                [exe, "run", control.name],
                cwd=control.parent,
                env=env,
                stdout=out,
                stderr=err,
                check=True,
            )
    # Compare every previous field against the immediate predecessor.
    with (home / "v111.csv").open() as old, (home / "v120.csv").open() as new:
        for number, (before, after) in enumerate(
            zip(csv.reader(old), csv.reader(new), strict=True)
        ):
            if number == 0:
                assert after[-1] == "peak_5min_mm_h"
            if before != after[:-1]:
                raise ValueError((i, number, before, after))
    return read_case(i, row, root)


def read_case(i, row, root):
    home = root / str(i)
    first = int(row["first_year"])
    expected = (date(first + int(row["years"]), 1, 1) - date(first, 1, 1)).days

    def rust(name):
        with (home / (name + ".csv")).open() as f:
            items = {}
            for r in csv.DictReader(f):
                key = (
                    int(r["ofe"]),
                    first + int(r["simulation_year"]) - 1,
                    int(r["julian_day"]),
                )
                assert key not in items
                items[key] = [
                    float(r[k]) for k in ("runoff_mm", "peak_mm_h", "sed_leave_kg_m")
                ]
                if name == "v120":
                    peak = r["peak_5min_mm_h"]
                    items[key].append(float(peak) if peak else None)
        return items

    a, b = rust("v100"), rust("v120")
    native = {}
    with next((home / "output").glob("*.wat.dat")).open() as f:
        assert "HOURLY" in next(f)
        for line in f:
            v = line.split()
            if v and v[0].isdigit():
                key = int(v[0]), int(v[2]), int(v[1])
                assert key not in native
                native[key] = [float(v[5]), 0.0, 0.0]
    assert native.keys() == a.keys() == b.keys() and len(b) == expected, (
        i,
        len(native),
        len(a),
        len(b),
        expected,
    )
    events = set()
    with next((home / "output").glob("*.element.dat")).open() as f:
        header = next(f).split()
        assert header[7] == "PeakRO" and header[23] == "SedLeave"
        next(f)
        for line in f:
            v = line.split()
            if not v or not v[0].isdigit():
                continue
            d = date(first + int(v[3]) - 1, int(v[2]), int(v[1]))
            key = int(v[0]), d.year, d.timetuple().tm_yday
            assert key not in events
            events.add(key)
            native[key][1:] = float(v[7]), float(v[23])
    missing = [k for k in native if native[k][0] > 0 and k not in events]
    if missing:
        raise ValueError((i, len(missing), missing[:2]))
    series = []
    for key in native:
        series.append(
            dict(
                case=i,
                ofe=key[0],
                year=key[1],
                day=key[2],
                **{
                    f"{m}_{q}": v
                    for m, model in (("f", native), ("a", a), ("b", b))
                    for q, v in zip(("runoff", "peak", "export", "p6b"), model[key])
                },
            )
        )
    assert all(v is None or math.isfinite(v) for r in series for v in r.values())
    write(home / "daily.csv", series)
    maxima = []
    totals = dict(
        case=i,
        station=row["station"],
        days=len(series),
        soil=row["soil"],
        ksflag=row["ksflag"],
        first=first,
        years=row["years"],
        element_rows=len(events),
        p6b_positive=sum((r["b_p6b"] or 0) > 0 for r in series),
        p6b_missing=sum(r["b_p6b"] is None for r in series),
    )
    for col in list(series[0])[4:]:
        values = [r[col] for r in series if r[col] is not None]
        totals[col] = (
            max(values) if col.endswith(("peak", "p6b")) else math.fsum(values)
        )
    for field in ("runoff", "peak", "export"):
        for x, y in [("f", "a"), ("a", "b"), ("f", "b")]:
            left, right = x + "_" + field, y + "_" + field
            rec = max(series, key=lambda r: abs(r[right] - r[left]))
            maxima.append(
                dict(
                    case=i,
                    ofe=rec["ofe"],
                    year=rec["year"],
                    day=rec["day"],
                    quantity=field,
                    left=left,
                    right=right,
                    before=rec[left],
                    after=rec[right],
                    delta=rec[right] - rec[left],
                    sum_abs=math.fsum(abs(r[right] - r[left]) for r in series),
                )
            )
    return totals, maxima, [r for r in series if (r["b_p6b"] or 0) > 0]


def main():
    if not __debug__:
        raise RuntimeError("enable Python assertions for the audit")
    parser = argparse.ArgumentParser(description=__doc__)
    for k in ("forest", "v100", "v111", "v120", "output"):
        parser.add_argument(k, type=Path)
    args = parser.parse_args()
    bins = [
        p.resolve(strict=True) for p in (args.forest, args.v100, args.v111, args.v120)
    ]
    hashes = [hashlib.sha256(p.read_bytes()).hexdigest() for p in bins]
    if hashes[0] != FOREST:
        raise ValueError("expected wepp_260430")
    for exe, version in zip(bins[1:], ("1.0.0", "1.1.1", "1.2.0"), strict=True):
        assert (
            subprocess.check_output([exe, "--version"], text=True).strip()
            == f"wepp-forest-rs {version}"
        )
    root = args.output.resolve()
    root.mkdir(parents=True)
    (root / "binaries.sha256").write_text(
        "".join(
            f"{h}  {k}\n"
            for h, k in zip(
                hashes, ("wepp_260430", "v100", "v111", "v120"), strict=True
            )
        )
    )
    with (stage.ROOT / "inventory.csv").open() as f:
        inv = list(csv.DictReader(f))
    with ThreadPoolExecutor(5) as pool:
        results = list(pool.map(lambda i: simulate(i, inv[i - 1], bins, root), IDS))
    write(root / "periods.csv", [r[0] for r in results])
    write(root / "maxima.csv", [row for r in results for row in r[1]])
    write(root / "peaks.csv", [row for r in results for row in r[2]])


if __name__ == "__main__":
    main()
