"""Route the low-critical-shear sensitivity deck from a pinned replay_m4 directory."""
import argparse
import json
import re
import csv
import os
from math import isclose
from datetime import date
from decimal import Decimal
from pathlib import Path
import shutil
import subprocess

from replay_m4 import BINARY, ROOT
from run_m4 import assemble
from outlet_compare import compare_rust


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


def check_deposition(trace, daily, records):
    event = None
    endpoints = []
    resumed = False
    for line in trace.read_text().splitlines():
        if line.startswith("SED event "):
            event = tuple(map(int, re.search(r"year=(\d+) day=(\d+)", line).groups()))
        elif event in ((1, 138), (1, 201)) and line.startswith("SED case12 "):
            segment = int(re.search(r"segment=(\d+)", line)[1])
            lower = float(re.search(r"lower_ft=(\S+)", line)[1])
            transitions = json.loads(re.search(r"transitions_ft=(\[[^\]]+\])", line)[1])
            if event == (1, 138):
                flux = json.loads(re.search(r"transition_flux_lb_s=(\[[^\]]+\])", line)[1])
                if segment != len(endpoints) + 1 or max(transitions) != lower:
                    raise ValueError(f"unexpected day-138 transition: {line}")
                endpoints.append(flux)
            elif segment == 10:
                resumed = isclose(max(transitions), 2644.68042, abs_tol=0.01) and max(transitions) < lower
    if len(endpoints) != 10 or not resumed or daily[1, 138] != Decimal("87.34"):
        raise ValueError("missing day-138 deposition or day-201 return to detachment")
    event = next(row for row in records if (row["year"], row["day"]) == ("1", "138"))
    if not (isclose(float(event["deposited_kg"]), 445.454879, abs_tol=0.0001)
            and isclose(float(event["detached_kg"]), 0.373709, abs_tol=0.0001)):
        raise ValueError(f"day-138 class exchange changed: {event}")
    if daily[3, 164] != Decimal("156.65"):
        raise ValueError("year 3/day 164 critical-outlet friction slope regression")
    for (year, day), peak in [((1, 138), 0.0144037092), ((2, 219), 0.02766)]:
        event = next(row for row in records if (int(row["year"]), int(row["day"])) == (year, day))
        if not isclose(float(event["peak_m3_s"]), peak, abs_tol=0.000005):
            raise ValueError(f"parabolic routing peak changed: {event}")
    for actual, expected in zip((endpoints[0], endpoints[-1]), (
            (0.000342249107, 0.000659276899, 0.000733680453, 0.000135283161, 0.0000151683921),
            (0.00342249101, 0.00727061217, 0.0109246080, 0.00566407631, 0.00113202453)), strict=True):
        if not all(isclose(a, b, abs_tol=5e-9) for a, b in zip(actual, expected, strict=True)):
            raise ValueError(f"day-138 class flux {actual}, expected {expected}")


def run(m4, dest, candidate, shallow=False, deposition=False):
    rust = ROOT / "target/release/wepp-forest-rs"
    source = m4 / "sediment"
    refs = {}
    for name, binary in [("release", m4 / BINARY.removesuffix("_hill")),
                         ("candidate", candidate), ("forest-pass", rust), ("rust-pass", rust)]:
        if binary is None:
            continue
        lane = dest / name
        runs = assemble(source / "runs", lane)
        if deposition:
            path = runs / "pw0.slp"
            data, count = re.subn(rb"(,\s*)[\d.]+", rb"\g<1>0.0010", path.read_bytes())
            if count != 10:
                raise ValueError(f"expected ten slope ordinates in {path}")
            path.write_bytes(data)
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
        if shallow or deposition:
            with (lane / "sediment.trace").open("w") as trace:
                subprocess.run(command, check=True, stderr=trace,
                               env={**os.environ, "WEPP_CHANNEL_SEDIMENT_TRACE": "1"})
        else:
            subprocess.run(command, check=True)
        control = m4 / ("sediment-rust-rust" if name == "rust-pass" else "sediment-forest-rust")
        if shallow:
            control = dest / "deep" / name
        for output in (() if deposition else ("chanwb.out", "chan.out")):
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
        if deposition and name == "forest-pass":
            check_deposition(lane / "sediment.trace", daily, records)
        first = records[0]
        if not deposition and ((daily[1, 1], daily[1, 2]) != (Decimal("13.73"), Decimal("13.91")) or not (
                float(first["inlet_sediment_kg"]) == 0 and 13.72 < float(first["detached_kg"]) < 13.74)):
            raise ValueError(f"day-one bed detachment regression: {first}")
        print(name, "raw kg", sum(Decimal(r["outlet_sediment_kg"]) for r in records),
              "detached kg", sum(Decimal(r["detached_kg"]) for r in records),
              "deposited kg", sum(Decimal(r["deposited_kg"]) for r in records))
        print(name, "total kg", sum(daily.values()), "day 3/153 kg", daily[3, 153])
        for ref, expected in refs.items():
            compare_rust(dest / ref, lane)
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
    variant = parser.add_mutually_exclusive_group()
    variant.add_argument("--shallow", action="store_true", help="use the 0.003 m floor")
    variant.add_argument("--deposition", action="store_true", help="use ten 0.0010 slope ordinates")
    args = parser.parse_args()
    candidate = args.candidate_watershed.resolve() if args.candidate_watershed else None
    destination = args.destination.resolve()
    if args.shallow:
        run(args.m4.resolve(), destination / "deep", candidate)
    run(args.m4.resolve(), destination, candidate, args.shallow, args.deposition)
