"""Route the low-critical-shear sensitivity deck from a pinned replay_m4 directory."""
import argparse
import json
import re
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


def check_transition(trace, daily):
    # Candidate CHNRT entry, indexed here from the inlet (0) to outlet (10).
    expected = {
        14: [(10, 0.00527015, None)],
        15: [(1, 0.00805839, None), (5, 0.00619224, None), (10, 0., 0.807677)],
        16: [(10, 0., 0.807956)],
    }
    seen = set()
    for line in trace.read_text().splitlines():
        match = re.match(r"SED event year=1 day=(14|15|16) depth_ft=(\[[^\]]+\]) erodible_width_ft=(\[[^\]]+\])", line)
        if match:
            day = int(match[1])
            seen.add(day)
            depths, widths = map(json.loads, match.groups()[1:])
            for i, depth, width in expected[day]:
                if abs(depths[i] - depth) > 1e-8 or (width is not None and abs(widths[i] - width) > 1e-6):
                    raise ValueError(f"unexpected geometry on day {day} at endpoint {i}: {line}")
    if seen != expected.keys() or [daily[1, d] for d in expected] != list(map(Decimal, ["8.66", "7.58", "5.96"])):
        raise ValueError("missing transition or incorrect outlet export")


def run(m4, dest, candidate, shallow=False):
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
            new = old.replace(b"19.0", b"0.5")
            if shallow and ext == "chn":
                new = new.replace(b"900.00000", b"0.00300")
            path.write_bytes(data.replace(old, new))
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
            if shallow:
                deep = dest / "deep" / name / "output/ebe_pw0.txt"
                def hydro(path):
                    return [row.split()[0:3] + row.split()[4:6] for row in path.read_text().splitlines()
                            if row.split() and row.split()[0].isdigit()]
                if hydro(deep) != hydro(lane / "output/ebe_pw0.txt"):
                    raise ValueError(f"{name} outlet water changed")
                deep_mass = forest_events(deep)
                mass = forest_events(lane / "output/ebe_pw0.txt")
                if mass.keys() != deep_mass.keys() or next((k for k in mass if mass[k] != deep_mass[k]), None) != (1, 15):
                    raise ValueError(f"{name} floor sensitivity timing changed")
            refs[name] = forest_events(lane / "output/ebe_pw0.txt")
            continue
        command = [rust, "watershed", runs / "pw0.run", lane / "routed"]
        if shallow:
            with (lane / "sediment.trace").open("w") as trace:
                subprocess.run(command, check=True, stderr=trace,
                               env={**os.environ, "WEPP_CHANNEL_SEDIMENT_TRACE": "1"})
        else:
            subprocess.run(command, check=True)
        control = m4 / ("sediment-rust-rust" if name == "rust-pass" else "sediment-forest-rust")
        if shallow:
            control = dest / "deep" / name
        for output in ("chanwb.out", "chan.out"):
            if (lane / "routed" / output).read_bytes() != (control / "routed" / output).read_bytes():
                raise ValueError(f"{name} changed {output}")
        with (lane / "routed/water_events.csv").open() as stream:
            records = list(csv.DictReader(stream))
        daily = {(int(r["year"]), int(r["day"])): Decimal(r["outlet_sediment_kg"]).quantize(Decimal(".01"))
                 for r in records}
        if len(records) != 1095 or len(daily) != 1095:
            raise ValueError("incomplete or duplicate daily exports")
        if shallow and name == "forest-pass":
            check_transition(lane / "sediment.trace", daily)
            if any(daily != reference for reference in refs.values()):
                raise ValueError("shallow Forest-pass daily exports differ at printed precision")
        first = records[0]
        if (daily[1, 1], daily[1, 2]) != (Decimal("13.73"), Decimal("13.91")) or not (
                float(first["inlet_sediment_kg"]) == 0 and 13.72 < float(first["detached_kg"]) < 13.74):
            raise ValueError(f"day-one bed detachment regression: {first}")
        print(name, "raw kg", sum(Decimal(r["outlet_sediment_kg"]) for r in records),
              "detached kg", sum(Decimal(r["detached_kg"]) for r in records))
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
    parser.add_argument("--shallow", action="store_true", help="use the 0.003 m floor")
    args = parser.parse_args()
    candidate = args.candidate_watershed.resolve() if args.candidate_watershed else None
    destination = args.destination.resolve()
    if args.shallow:
        run(args.m4.resolve(), destination / "deep", candidate)
    run(args.m4.resolve(), destination, candidate, args.shallow)
