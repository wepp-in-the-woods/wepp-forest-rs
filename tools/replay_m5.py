"""Route the low-critical-shear sensitivity deck from a pinned replay_m4 directory."""
from convert_run import stage_control
import argparse
import json
import re
import csv
import os
from math import exp, isclose, isfinite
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


def check_limited(trace, daily):
    # Routed day 2/88 water: 79.70469 m3 and 0.009719603 m3/s. The
    # matched native-water regression independently checks DETACH with Forest inputs.
    expected = {(1, 201): (False, [0.99236733]), (2, 88): (True, [0.98215407, 0.46951041])}
    trials = {}
    accepted = {}
    for line in trace.read_text().splitlines():
        if line.startswith("SED event "):
            event = tuple(map(int, re.search(r"year=(\d+) day=(\d+)", line).groups()))
            prior = event[0], event[1] - 1
            if prior in accepted:
                floor = json.loads(re.search(r"depth_ft=(\[[^\]]+\])", line)[1])[-1]
                if floor != accepted[prior]:
                    raise ValueError(f"accepted depth did not persist after {prior}")
        elif line.startswith("SED limited "):
            if event not in expected or event in trials:
                raise ValueError(f"unexpected limited event {event}")
            case34 = str(expected[event][0]).lower()
            if not line.startswith(f"SED limited segment=10 case34={case34} "):
                raise ValueError(f"incorrect DETACH entry: {line}")
            span = float(re.search(r"span_ft=(\S+)", line)[1])
            # Candidate 2219599f, DETACH entry: X(11) minus XDEMAX (ft).
            lower_station = 2933.2138671875
            last_crossing = 2644.680419921875 if event == (1, 201) else 2639.892822265625
            if span != lower_station - last_crossing:
                raise ValueError(f"detaching span changed on {event}: {span}")
            trials[event] = []
        elif line.startswith("SED trial "):
            trials[event].append(float(re.search(r"excess=(\S+)", line)[1]))
        elif line.startswith("SED accepted "):
            accepted[event] = float(re.search(r"depth_ft=(\S+)", line)[1])
    if trials.keys() != expected.keys() or accepted.keys() != expected.keys():
        raise ValueError("missing limited events")
    for key, (_, values) in expected.items():
        if not all(isclose(a, b, abs_tol=2e-6) for a, b in zip(trials[key], values, strict=True)):
            raise ValueError(f"trial excess changed on {key}: {trials[key]}")
    # At this f32 depth each extra trial incision is several representable steps.
    if accepted[2, 88] != 2952.583 or daily[2, 88] != Decimal("67.96") or daily[1, 201] != Decimal("33.00"):
        raise ValueError("accepted floor depth or capacity-limited outlet flux changed")


def trace_array(line, field):
    return json.loads(re.search(rf"{field}=(\[[^\]]+\])", line)[1])


def check_enddet(trace, erodibility):
    """Verify CASE IV search exits and the five-class handoff on natural water."""
    expected = ({(2, 88, 9): 1} if erodibility == "0.003" else
                {(1, day, segment): 2 for day, segment in [(7, 9), (10, 9), (14, 10), (15, 10)]})
    counts = {}
    accepted = {}
    checked = set()
    with trace.open() as lines:
        for line in lines:
            if line.startswith("SED event "):
                event = tuple(map(int, re.search(r"year=(\d+) day=(\d+)", line).groups()))
            elif line.startswith("SED enddet "):
                segment, evaluation = map(int, re.search(r"segment=(\d+) evaluation=(\d+)", line).groups())
                key = (*event, segment)
                counts[key] = counts.get(key, 0) + 1
                if evaluation != counts[key]:
                    raise ValueError(f"incorrect trial sequence at {key}")
                width = float(re.search(r"width_ft=(\S+)", line)[1])
                accepted[key] = [cap * width for cap in trace_array(line, "capacity")]
            elif line.startswith("SED segment="):
                segment = int(re.search(r"segment=(\d+)", line)[1])
                key = (*event, segment)
                if key in accepted and trace_array(line, "downstream_rate_lb_s_ft") != [0.] * 5:
                    raise ValueError(f"nonzero lower rate at {key}")
                upstream = (*event, segment - 1)
                if upstream in accepted:
                    if trace_array(line, "upstream_lb_s") != accepted[upstream]:
                        raise ValueError(f"incorrect downstream flux from {upstream}")
                    checked.add(upstream)
    if counts != expected or checked != {k for k in expected if k[2] < 10}:
        raise ValueError(f"unexpected ENDDET history {counts}, handoffs {checked}")


def check_top_fed(trace, daily):

    event = None
    seen = set()
    case12 = set()
    constant = set()
    first = [0.0038886026, 0.00444754 + (0.0171602 - 0.00444754) * exp(-0.000708729 * 293.321),
             0.0167361032, 0.00604330469, 0.00110008859]
    outlet = [0.00388906384, 0.00640639057, 0.0107154874, 0.00604976527, 0.00111185922]
    for line in trace.read_text().splitlines():
        if line.startswith("SED event "):
            event = tuple(map(int, re.search(r"year=(\d+) day=(\d+)", line).groups()))
        elif line.startswith("SED case12 "):
            case12.add((event, int(re.search(r"segment=(\d+)", line)[1])))
        elif line.startswith("SED constant "):
            flux = trace_array(line, "lower_flux_lb_s")
            if len(flux) != 5 or not all(isfinite(v) and v >= 0 for v in flux):
                raise ValueError(f"invalid constant-discharge flux: {line}")
            segment = int(re.search(r"segment=(\d+)", line)[1])
            constant.add((event, segment))
            if event == (1, 211) and segment in (1, 10):
                target = first if segment == 1 else outlet
                if not all(isclose(a, b, abs_tol=5e-8) for a, b in zip(flux, target, strict=True)):
                    raise ValueError(f"day-211 flux mismatch: {line}")
                seen.add(segment)
        elif event == (1, 211) and line.startswith("SED segment=10 "):
            if not all(v > 0 for v in trace_array(line, "downstream_rate_lb_s_ft")):
                raise ValueError("expected resumed outlet detachment")
            seen.add("detachment")
    days = [(1, 211), (1, 219), (2, 135), (2, 240), (2, 242), (3, 204), (3, 236)]
    if case12 & constant != {(day, segment) for day in days for segment in range(1, 11)}:
        raise ValueError("constant-discharge CASE12 event coverage changed")
    if seen != {1, 10, "detachment"} or daily[1, 211] != Decimal("53.29"):
        raise ValueError("day-211 constant-flow handoff changed")


def forest_mass(lane, binary, daily):
    log = lane / "mass.log"
    with log.open("w") as output:
        subprocess.run(["gdb", "-nx", "-batch", binary, "-x", ROOT / "tools/m5-channel-mass.gdb"],
                       cwd=lane / "runs", stdout=output, stderr=subprocess.STDOUT, check=True,
                       env={k: v for k, v in os.environ.items()
                            if k not in ("WEPP_WQ_CONFIG", "WEPP_WQ_BUDGET_FILE")})
    raw = {}
    for line in log.read_text().splitlines():
        if line.startswith("MASS "):
            _, year, day, volume, peak, mass, detached, deposited = line.split()
            key = int(year), int(day)
            if key in raw or key not in daily:
                raise ValueError(f"invalid CHNRT key {key}")
            raw[key] = Decimal(mass)
    if not raw or "COMPLETED WATERSHED SIMULATION SUCCESSFULLY" not in log.read_text():
        raise ValueError(f"incomplete Forest probe in {log}")
    # No CHNRT call on dry days. Validate all raw exports against EBE.
    for key, printed in daily.items():
        if raw.setdefault(key, Decimal(0)).quantize(Decimal(".01")) != printed:
            raise ValueError(f"raw mass mismatch on {key} in {log}")
    with (lane / "raw-mass.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["year", "day", "outlet_sediment_kg"])
        for key in sorted(raw):
            writer.writerow([*key, raw[key]])
    totals = sum(raw.values()), Decimal(detached), Decimal(deposited)
    print(lane, "raw outlet, gross segment entrainment/deposition kg", *totals)
    return totals


def compare_mass_history(lane, control, label):
    def load(path):
        with path.open() as stream:
            return {(int(r["year"]), int(r["day"])): Decimal(r["outlet_sediment_kg"])
                    for r in csv.DictReader(stream)}
    before, after = load(control), load(lane)
    if len(after) != 1095 or after.keys() != before.keys():
        raise ValueError(f"incomplete raw mass comparison for {label}")
    delta = {key: value - before[key] for key, value in after.items()}
    worst = max(delta, key=lambda key: abs(delta[key]))
    print(label, "raw cumulative change kg", sum(delta.values()), "largest daily change kg",
          delta[worst], worst, "from", before[worst], "to", after[worst])


def run(m4, dest, candidate, shallow=False, deposition=False, limited=False, probe=False, erodibility="0.002", control_dir=None, top_fed=False):
    rust = ROOT / "target/release/wepp-forest-rs"
    source = m4 / "sediment"
    refs = {}
    reference_totals = {}
    control_dir = control_dir or dest / "control"
    for name, binary in [("release", m4 / BINARY.removesuffix("_hill")),
                         ("candidate", candidate), ("forest-pass", rust), ("rust-pass", rust)]:
        if binary is None:
            continue
        lane = dest / name
        if erodibility != "0.002":
            producer = control_dir / name
            runs = assemble(producer / "runs", lane)
            for ext in ("chn", "sol"):
                path = runs / f"pw0.{ext}"
                data = path.read_bytes()
                field = b" 0.002 0.5"
                if data.count(field) != 1:
                    raise ValueError(f"expected the limited erodibility and shear in {path}")
                path.write_bytes(data.replace(field, b" " + erodibility.encode() + b" 0.5"))
        else:
            runs = assemble(source / "runs", lane)
            if top_fed:
                path = runs / "pw0.str"
                row = b"2    2 3 1   0 0 0   0 0 0"
                data = path.read_bytes()
                if data.count(row) != 1:
                    raise ValueError(f"unexpected topology in {path}")
                path.write_bytes(data.replace(row, row.replace(b"2 3 1", b"2 1 3")))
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
                if limited:
                    if new.count(b"1e-06 0.5") != 1:
                        raise ValueError(f"unexpected erodibility in {path}")
                    new = new.replace(b"1e-06 0.5", b"0.002 0.5")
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
            if limited:
                for output in ("chan.out", "chanwb.out"):
                    if (runs / output).read_bytes() != (control_dir / name / "runs" / output).read_bytes():
                        raise ValueError(f"{name} changed {output}")
            refs[name] = forest_events(lane / "output/ebe_pw0.txt")
            if erodibility != "0.002":
                expected_events, totals = (
                    ({(2, 88): "67.74"}, ("12795.48", "12810.34")) if erodibility == "0.003"
                    else ({(1, 7): "1322.53", (1, 10): "1101.72"}, ("27457.80", "27470.50")))
                if (sum(refs[name].values()) != Decimal(totals[int(name == "candidate")])
                        or any(refs[name][key] != Decimal(value) for key, value in expected_events.items())):
                    raise ValueError(f"{name} reference sediment export changed")
            if probe:
                reference_totals[name] = forest_mass(lane, binary, refs[name])
                if limited:
                    compare_mass_history(lane / "raw-mass.csv", control_dir / name / "raw-mass.csv",
                                         f"{name} versus water control")
            continue
        command = [rust, "watershed", stage_control(runs / "pw0.run"), lane / "routed"]
        if shallow or deposition:
            with (lane / "sediment.trace").open("w") as trace:
                subprocess.run(command, check=True, stderr=trace,
                               env={**os.environ, "WEPP_CHANNEL_SEDIMENT_TRACE": "1"})
        else:
            subprocess.run(command, check=True)
        control = m4 / ("sediment-rust-rust" if name == "rust-pass" else "sediment-forest-rust")
        if shallow:
            control = dest / "deep" / name
        if limited:
            control = control_dir / name
        for output in (() if deposition and not limited else ("chanwb.out", "chan.out")):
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
        if top_fed and any(not isfinite(mass) or mass < 0 for mass in
                           (float(r["outlet_sediment_kg"]) for r in records)):
            raise ValueError(f"{name} produced invalid outlet mass")
        if top_fed and name == "forest-pass":
            check_top_fed(lane / "sediment.trace", daily)
        if deposition and not top_fed and not limited and name == "forest-pass":
            check_deposition(lane / "sediment.trace", daily, records)
        if limited and erodibility == "0.002" and name == "forest-pass":
            check_limited(lane / "sediment.trace", daily)
        if erodibility != "0.002":
            check_enddet(lane / "sediment.trace", erodibility)
        if probe:
            totals = [sum(Decimal(row[field]) for row in records)
                      for field in ("outlet_sediment_kg", "detached_kg", "deposited_kg")]
            if limited:
                compare_mass_history(lane / "routed/water_events.csv", control / "routed/water_events.csv",
                                     f"{name} versus water control")
            for ref, values in reference_totals.items():
                compare_mass_history(lane / "routed/water_events.csv", dest / ref / "raw-mass.csv",
                                     f"{name} versus {ref}")
                print(name, ref, "raw outlet, entrainment, deposition differences kg",
                      *[a - b for a, b in zip(totals, values, strict=True)])
        first = records[0]
        if not deposition and ((daily[1, 1], daily[1, 2]) != (Decimal("13.73"), Decimal("13.91")) or not (
                float(first["inlet_sediment_kg"]) == 0 and 13.72 < float(first["detached_kg"]) < 13.74)):
            raise ValueError(f"day-one bed detachment regression: {first}")
        print(name, "raw kg", sum(Decimal(r["outlet_sediment_kg"]) for r in records),
              "gross class entrainment kg", sum(Decimal(r["detached_kg"]) for r in records),
              "gross class deposition kg", sum(Decimal(r["deposited_kg"]) for r in records))
        print(name, "total kg", sum(daily.values()), "day 3/153 kg", daily[3, 153])
        for ref, expected in refs.items():
            compare_rust(dest / ref, lane, lane / f"{ref}-timestep-key-differences.csv"
                         if top_fed or erodibility != "0.002" else None)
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
    variant.add_argument("--top-fed", action="store_true", help="route the deposition deck with H3 at the top")
    variant.add_argument("--limited", action="store_true", help="raise low-gradient channel erodibility to 0.002")
    variant.add_argument("--enddet", choices=["0.003", "0.01"], help="route a limited-deck erodibility sensitivity")
    parser.add_argument("--limited-control", type=Path, help="completed --limited output for water and mass comparisons")
    args = parser.parse_args()
    if bool(args.enddet) != bool(args.limited_control):
        parser.error("--enddet and --limited-control must be supplied together")
    candidate = args.candidate_watershed.resolve() if args.candidate_watershed else None
    destination = args.destination.resolve()
    if args.shallow:
        run(args.m4.resolve(), destination / "deep", candidate)
    if args.limited:
        run(args.m4.resolve(), destination / "control", candidate, deposition=True, probe=True)
    if args.enddet:
        run(args.m4.resolve(), destination, candidate, deposition=True, limited=True, probe=True,
            erodibility=args.enddet, control_dir=args.limited_control.resolve())
    else:
        run(args.m4.resolve(), destination, candidate, args.shallow, args.deposition or args.limited or args.top_fed, args.limited, probe=args.limited or args.top_fed, top_fed=args.top_fed)
