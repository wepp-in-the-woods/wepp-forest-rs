"""Replay the local six-year Palouse harvest watershed with daily peak output."""
import argparse
import csv
from datetime import date, timedelta
import json
from pathlib import Path
import shutil
import subprocess

from replay_p1 import ROOT
from replay_subtle_network import extract_binaries, reference, stage

SOURCE = Path("/wc1/runs/pa/palouse-harvest-local-20261202/wepp/runs")
DIGEST = "eba24418ac0c1998040ccb4a06410b8a56beed22d26abc4f0abccdeb85f561be"


def rows(path):
    with path.open() as stream:
        return [parts for line in stream if (parts := line.split()) and parts[0].isdigit()]


def comparison(rust, native):
    report = {}
    for name, fields in [("chan.out", ("peak_time_s", "peak_m3_s")),
                         ("chanwb.out", ("inflow_m3", "outflow_m3", "storage_m3",
                                         "baseflow_m3", "loss_m3", "balance_m3"))]:
        actual, expected = rows(rust / name), rows(native / "runs" / name)
        if len(expected) != 2192 or len(actual) != len(expected):
            raise ValueError(f"incomplete {name}")
        for n, (left, right) in enumerate(zip(actual, expected)):
            when = date(2008, 1, 1) + timedelta(days=n)
            key = [str(when.year), str(when.timetuple().tm_yday), "4", "1"]
            if left[:4] != key or right[:4] != key:
                raise ValueError(f"{name} key mismatch at {when}")
        for col, field in enumerate(fields, 4):
            deltas = [abs(float(a[col]) - float(b[col])) for a, b in zip(actual, expected)]
            idx = deltas.index(max(deltas))
            report[field] = dict(differing=sum(v != 0 for v in deltas),
                                 worst_date=str(date(2008, 1, 1) + timedelta(days=idx)),
                                 rust=float(actual[idx][col]), forest=float(expected[idx][col]))
            if field == "balance_m3":
                report[field]["sum"] = [sum(float(row[col]) for row in side)
                                        for side in (actual, expected)]
    native_events = rows(native / "output/ebe_pw0.txt")
    with (rust / "water_events.csv").open() as stream:
        actual = list(csv.DictReader(stream))
    if len(actual) != 2192 or len(native_events) != 2192:
        raise ValueError("incomplete sediment series")
    for n, (event, ref) in enumerate(zip(actual, native_events)):
        when = date(2008, 1, 1) + timedelta(days=n)
        if (event["year"], event["day"], event["element"]) != (
                str(when.year), str(when.timetuple().tm_yday), "4") or (
                int(ref[2]) + 2007, int(ref[1]), int(ref[0]), int(ref[-1])) != (
                when.year, when.month, when.day, 4):
            raise ValueError(f"outlet keys differ at {when}")
    export = [float(row["outlet_sediment_kg"]) for row in actual]
    report.update(days=len(actual), raw_export_kg=sum(export),
                  rust_printed_export_kg=round(sum(round(mass, 2) for mass in export), 2),
                  forest_printed_export_kg=round(sum(float(row[6]) for row in native_events), 2))
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--candidate-watershed", type=Path)
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    extract_binaries(args.forest, dest)
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=ROOT, check=True)
    rust = ROOT / "target/release/wepp-forest-rs"
    consumers = {"release": dest / "wepp_261207"}
    if args.candidate_watershed:
        consumers["candidate"] = args.candidate_watershed.resolve()
    report = {}
    for producer in ("forest", "rust"):
        folder = dest / producer
        runs = stage(args.source, folder, DIGEST)
        errors = {}
        for hill in (1, 2, 3):
            deck = runs / f"p{hill}.run"
            if producer == "forest":
                reference(dest / "wepp_261207_hill", deck, "HILLSLOPE", folder / f"p{hill}.log")
            else:
                path = folder / f"output/H{hill}.hbp"
                with path.open("wb") as stream:
                    result = subprocess.run([rust, "write-pass", deck, str(hill)], stdout=stream,
                                            stderr=subprocess.PIPE, text=True)
                if result.returncode:
                    path.unlink()
                    errors[hill] = result.stderr.strip()
        if errors:
            report[producer] = dict(pass_production_failures=errors)
            continue
        routed = folder / "routed"
        subprocess.run([rust, "watershed", runs / "pw0.run", routed], check=True)
        report[producer] = {}
        for consumer, binary in consumers.items():
            lane = folder / consumer
            native = stage(args.source, lane, DIGEST)
            for hill in (1, 2, 3):
                name = f"H{hill}.hbp"
                shutil.copyfile(folder / "output" / name, lane / "output" / name)
            reference(binary, native / "pw0.run", "WATERSHED", lane / "pw0.log")
            report[producer][consumer] = comparison(routed, lane)
    (dest / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
