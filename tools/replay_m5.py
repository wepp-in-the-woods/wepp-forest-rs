"""Route the low-critical-shear sensitivity deck from a pinned replay_m4 directory."""
import argparse
import csv
import os
from datetime import date
from decimal import Decimal
from pathlib import Path
import shutil
import subprocess

from replay_m4 import BINARY, ROOT
from run_m4 import assemble


def forest_events(path):
    rows = {}
    for line in path.read_text().splitlines():
        cols = line.split()
        if cols and cols[0].isdigit():
            day, month, year = map(int, cols[:3])
            key = year, date(year, month, day).timetuple().tm_yday
            if key in rows:
                raise ValueError(f"duplicate event {key}")
            rows[key] = Decimal(cols[6])
    return rows


def run(m4, dest, candidate):
    rust = ROOT / "target/release/wepp-forest-rs"
    source = m4 / "sediment"
    refs = {}
    for name, binary in [("release", m4 / BINARY.removesuffix("_hill")),
                         ("candidate", candidate), ("forest-pass", rust), ("rust-pass", rust)]:
        if binary is None:
            continue
        lane = dest / name
        runs = assemble(source / "runs", lane)
        for ext, row in [("chn", "0.04 1e-06 19.0 900.00000 0.00010"),
                         ("sol", "Bidart_1 MPM 2 0.02 0.75 4649000 1e-06 19.0")]:
            path = runs / f"pw0.{ext}"
            data = path.read_bytes()
            old = row.encode()
            if data.count(old) != 1:
                raise ValueError(f"unexpected critical shear input in {path}")
            path.write_bytes(data.replace(old, old.replace(b"19.0", b"0.5")))
        producer = m4 / "sediment-rust-rust" if name == "rust-pass" else source
        for hill in range(1, 4):
            shutil.copy(producer / f"output/H{hill}.hbp", lane / "output")
        if binary != rust:
            with (runs / "pw0.run").open() as control, (lane / "log").open("w") as log:
                subprocess.run([binary], cwd=runs, stdin=control, stdout=log, check=True,
                               env={k: v for k, v in os.environ.items()
                                    if k not in ("WEPP_WQ_CONFIG", "WEPP_WQ_BUDGET_FILE")})
            if "COMPLETED WATERSHED SIMULATION SUCCESSFULLY" not in (lane / "log").read_text():
                raise ValueError(f"incomplete {name} replay")
            refs[name] = forest_events(lane / "output/ebe_pw0.txt")
            continue
        subprocess.run([rust, "watershed", runs / "pw0.run", lane / "routed"], check=True)
        control = m4 / ("sediment-rust-rust" if name == "rust-pass" else "sediment-forest-rust")
        for output in ("chanwb.out", "chan.out"):
            if (lane / "routed" / output).read_bytes() != (control / "routed" / output).read_bytes():
                raise ValueError(f"{name} changed {output}")
        with (lane / "routed/water_events.csv").open() as stream:
            records = list(csv.DictReader(stream))
        daily = {(int(r["year"]), int(r["day"])): Decimal(r["outlet_sediment_kg"]).quantize(Decimal(".01"))
                 for r in records}
        if len(records) != 1095 or len(daily) != 1095:
            raise ValueError("incomplete or duplicate daily exports")
        first = records[0]
        if (daily[1, 1], daily[1, 2]) != (Decimal("13.73"), Decimal("13.91")) or not (
                float(first["inlet_sediment_kg"]) == 0 and 13.72 < float(first["detached_kg"]) < 13.74):
            raise ValueError(f"day-one bed detachment regression: {first}")
        print(name, "total kg", sum(daily.values()), "day 3/153 kg", daily[3, 153])
        for ref, expected in refs.items():
            if expected.keys() != daily.keys():
                raise ValueError(f"{ref} event dates differ")
            differences = {k: daily[k] - expected[k] for k in daily}
            with (lane / f"{ref}-daily.csv").open("w", newline="") as stream:
                writer = csv.writer(stream)
                writer.writerow(["year", "day", "rust_kg", "forest_kg", "difference_kg"])
                for key, difference in differences.items():
                    writer.writerow([*key, daily[key], expected[key], difference])
            worst = max(differences, key=lambda k: abs(differences[k]))
            print(ref, "total kg", sum(expected.values()), "worst", worst, daily[worst],
                  expected[worst], "different printed events", sum(bool(v) for v in differences.values()),
                  "positive-event timing differences", sum((daily[k] > 0) != (expected[k] > 0) for k in daily))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("m4", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--candidate-watershed", type=Path)
    args = parser.parse_args()
    run(args.m4.resolve(), args.destination.resolve(),
        args.candidate_watershed.resolve() if args.candidate_watershed else None)
