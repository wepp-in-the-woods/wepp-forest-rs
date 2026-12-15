"""Rebuild both three-hill references and compare physical daily pass fluxes."""
from convert_run import stage_control
import argparse
import csv
import os
import math
from pathlib import Path
import re
import subprocess
import shutil
from outlet_compare import compare, compare_rust, series
from run_m4 import assemble, fixture, write_passes

from replay_p1 import ROOT, PIN, BINARY


def record_hill(rows, row, hill):
    key = int(row["year"]), int(row["day"]), hill
    fields = ("surface_m3", "lateral_m3", "baseflow_m3", "sediment_kg")
    if key in rows or not all(math.isfinite(float(row[f])) for f in fields):
        raise ValueError(f"duplicate or nonfinite hillslope record {key}")
    rows[key] = row


def check_frost(lane, work, balance):
    """Exercise freeze, overnight conductivity and spring recovery on the routed deck."""
    entry, end, transmission = {}, {}, {}
    first_recession = None
    date_key = None
    for line in (lane/"frost.trace").read_text().splitlines():
        if line.startswith("TRNLOS "):
            _, year, day, ks, suction, duration, runon, liquid = line.split()
            transmission[int(year), int(day)] = float(duration), float(suction)
            continue
        if line.startswith("QINF "):
            if first_recession is None:
                first_recession = date_key, tuple(map(float, line.split()[1:]))
            continue
        tag, year, day, *fields = line.split()
        date_key = int(year), int(day)
        records = {"INFPAR": entry, "END": end}[tag]
        key = int(year), int(day)
        values = tuple(map(float, fields))
        if key in records or not all(map(math.isfinite, values)):
            raise ValueError(f"invalid frost trace {line}")
        records[key] = values
    reference = {(int(row[2]), int(row[1])): float(row[14]) for row in balance}
    if entry.keys() != reference.keys() or end.keys() != reference.keys():
        raise ValueError("incomplete channel frost trace")
    depth, ice, incoming, ks = entry[1, 2][:4]
    for measured, expected in zip((depth, ice, incoming, ks, entry[1, 3][2]),
                                  (0.0143533833, 0.00270682015, 5.96046235e-8,
                                   1.33399614e-9, ks), strict=True):
        if not math.isclose(measured, expected, rel_tol=2e-5):
            raise ValueError(f"day 2 INFPAR {measured} versus {expected}")
    # Day 60 has a known sub-millimetre residual. Day 61 must thaw completely.
    for day, tolerance in [(1, 0.005), (2, 0.005), (60, 1.), (61, 0.005)]:
        key = 1, day
        print(lane.name, "day", day, "ending ice mm Rust/Forest", end[key][0], reference[key])
        if abs(end[key][0] - reference[key]) > tolerance:
            raise ValueError(f"freeze/thaw regression on {key}")
    daily = series(lane/"routed/chanwb.out", "daily")
    ref = series(work/"runs/chanwb.out", "daily")
    for idx in (1, 2, 4):
        if daily[1, 2, 4, 1][idx] != ref[1, 2, 4, 1][idx]:
            raise ValueError("day 2 channel water balance regression")
    if work.name == "sediment":
        # Independent P23 probe of the corrected Forest caller and ponding solve.
        expected_args = (0.38731882, 894., 1.87596011e-12, 15401.418, 4.33647077e-11, 0.838475585)
        if first_recession is None or first_recession[0] != (1, 28) or not all(
            math.isclose(a, b, rel_tol=3e-5)
            for a, b in zip(first_recession[1], expected_args, strict=True)
        ):
            raise ValueError(f"first P23 recession operands: {first_recession}")
        row = daily[1, 28, 4, 1]
        if (row[4], row[1], row[2]) != (0.01, 525.34, 15.52):
            raise ValueError(f"P23 day 28 recession balance: {row}")
    if lane.name == "sediment-forest-rust":
        # Same Forest HBP shards. Day 210 has a contributing surface event.
        for key, expected in [((1, 61), 86400), ((1, 210), 13788), ((3, 243), 86400)]:
            if transmission[key][0] != expected:
                raise ValueError(f"P23 runon duration {key}: {transmission[key]}")
        if not math.isclose(transmission[3, 243][1], 0.000341444, rel_tol=2e-5):
            raise ValueError(f"P23 day 243 suction: {transmission[3, 243]}")
        row = daily[3, 243, 4, 1]
        if (row[4], row[1], row[2]) != (5.76, 19.81, 1.00):
            raise ValueError(f"P23 day 243 transmission balance: {row}")
    rise = (1, 2, 4, 1, 2400)
    actual = series(lane/"routed/chan.out", "timestep")[rise]
    expected = series(work/"runs/chan.out", "timestep")[rise]
    print(lane.name, "day 2 Ks in/out", incoming, ks, "rise at 2400 s", actual, expected)
    if actual != expected:
        raise ValueError("day 2 hydrograph rise regression")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--candidate-watershed", type=Path,
                        help="also route the same passes with a local Forest candidate")
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True)
    git = ["git", "-C", args.forest.resolve()]

    def extract(source, target):
        with target.open("wb") as output:
            subprocess.run([*git, "show", f"{PIN}:{source}"], stdout=output, check=True)

    rust = ROOT / "target/release/wepp-forest-rs"
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=ROOT, check=True)
    for name in (BINARY, BINARY.removesuffix("_hill")):
        extract(f"release/{name}", dest/name)
        (dest/name).chmod(0o755)
    env = {key: value for key, value in os.environ.items()
           if key not in ("WEPP_WQ_CONFIG", "WEPP_WQ_BUDGET_FILE")}
    for case, slot3 in [("baseline", 3), ("sediment", 23)]:
        work = dest/case
        runs = fixture(args.forest, work, slot3)

        def simulate(deck, binary, kind):
            with (runs/deck).open() as control, (work/f"{deck}.log").open("w") as log:
                subprocess.run([dest/binary], cwd=runs, env=env, stdin=control, stdout=log,
                               stderr=subprocess.STDOUT, check=True, timeout=90)
            if f"COMPLETED {kind} SIMULATION SUCCESSFULLY" not in (work/f"{deck}.log").read_text():
                raise RuntimeError(f"{case}/{deck} incomplete")

        actual = {}
        for hill in (1, 2, 3):
            deck = runs/f"p{hill}.run"
            simulate(deck.name, BINARY, "HILLSLOPE")
            csvpath = work/f"rust-H{hill}.csv"
            with csvpath.open("w") as stream:
                subprocess.run([rust, "run", stage_control(deck), "--output", "boundary"], stdout=stream, check=True)
            with csvpath.open() as stream:
                for row in csv.DictReader(stream):
                    record_hill(actual, row, hill)
        simulate("pw0.run", BINARY.removesuffix("_hill"), "WATERSHED")
        with (work/"pass.csv").open("w") as stream:
            subprocess.run([rust, "pass-boundary", stage_control(runs/"pw0.run")], stdout=stream, check=True)
        with (work/"pass.csv").open() as stream:
            reference = {}
            for row in csv.DictReader(stream):
                record_hill(reference, row, int(row["hill"]))
        if actual.keys() != reference.keys() or len(reference) != 3*1095:
            raise ValueError(f"{case} mismatched physical hill/day keys")
        print(case)
        if slot3 == 23:
            key = (3, 153, 3)
            for label, records in [("Rust", actual), ("Forest HBP", reference)]:
                mass = float(records[key]["sediment_kg"])
                if abs(mass - 1102.57) > 0.25:
                    raise ValueError(f"{label} H3 day 153 delivered {mass} kg")
                print(label, "year 3/day 153 H3 sediment kg", mass)
            outlet = next(line.split() for line in (work/"output/ebe_pw0.txt").read_text().splitlines()
                          if line.split()[:3] == ["2", "6", "3"])
            print("Forest outlet sediment kg", outlet[6])
        for field in ("surface_m3", "lateral_m3", "baseflow_m3", "sediment_kg"):
            errors = {key: abs(float(actual[key][field]) - float(row[field])) for key, row in reference.items()}
            first = next((key for key in sorted(errors) if errors[key] > 0.001), None)
            largest = max(errors, key=errors.get)
            print(field, "max abs", errors[largest], largest, "first >0.001", first,
                  (actual[first][field], reference[first][field]) if first else "")
        samples = [line.split() for line in (runs/"chan.out").read_text().splitlines()
                   if re.match(r"^\s*\d+\s", line)]
        peak = max(samples, key=lambda row: float(row[5]))
        print("Forest hydrograph rows", len(samples), "peak (year/day/element/channel/time/Q)", peak)
        loss = (work/"output/loss_pw0.txt").read_text()
        for label in ("Avg. Ann. sediment discharge", "Avg. Ann. water discharge", "Total contributing area"):
            print(next(line for line in reversed(loss.splitlines()) if line.startswith(label)))
        channel = [line.split() for line in (runs/"chanwb.out").read_text().splitlines()
                   if re.match(r"^\s*\d+\s", line)]
        runon = [line.split() for line in (work/"output/chnwb.txt").read_text().splitlines()
                 if re.match(r"^\s*1\s", line)]
        if len(channel) != 1095 or len(runon) != 1095:
            raise ValueError("incomplete Forest daily output")
        for label, records in [("Forest HBP", reference), ("Rust", actual)]:
            errors = {}
            for row in runon:
                year, day = int(row[2]), int(row[1])
                volume = sum(float(records[year, day, hill][field])
                             for hill in (2, 3, 1)
                             for field in ("surface_m3", "lateral_m3", "baseflow_m3"))
                measured = float(row[10]) * float(row[21]) / 1000
                errors[year, day] = abs(volume - measured)
            worst = max(errors, key=errors.get)
            print(label, "upstream runon max abs m3", errors[worst], worst)
        peaks = [max((row for row in runon if int(row[2]) == year), key=lambda row: float(row[10]))
                 for year in (1, 2, 3)]
        print("Forest integrated daily outlet m3", sum(float(row[5]) for row in channel),
              "day 2 outlet/storage m3", channel[1][5:7], "runon peak days", [row[1] for row in peaks])

        mixed = dest/f"{case}-rust-forest"
        mr = assemble(runs, mixed)
        write_passes(rust, mr)
        with (mr/"pw0.run").open() as control, (mixed/"watershed.log").open("w") as log:
            subprocess.run([dest/BINARY.removesuffix("_hill")], cwd=mr, env=env, stdin=control,
                           stdout=log, stderr=subprocess.STDOUT, check=True, timeout=90)
        if "COMPLETED WATERSHED SIMULATION SUCCESSFULLY" not in (mixed/"watershed.log").read_text():
            raise RuntimeError("Rust passes failed Forest watershed replay")
        compare(work, mixed)
        for producer in ("forest", "rust"):
            lane = dest/f"{case}-{producer}-rust"
            lr = assemble(runs, lane)
            if producer == "rust":
                write_passes(rust, lr)
            else:
                for hill in range(1, 4):
                    shutil.copyfile(work/f"output/H{hill}.hbp", lane/f"output/H{hill}.hbp")
            with (lane/"frost.trace").open("w") as trace:
                subprocess.run([rust, "watershed", stage_control(lr/"pw0.run"), lane/"routed"], check=True,
                               env={**env, "WEPP_CHANNEL_FROST_TRACE": "1",
                                    "WEPP_CHANNEL_RECESSION_TRACE": "1"}, stderr=trace)
            check_frost(lane, work, runon)
            compare_rust(work, lane)
            if args.candidate_watershed:
                target = dest/"candidate"/producer/case
                cr = assemble(runs, target)
                for hill in range(1, 4):
                    shutil.copyfile(lane/f"output/H{hill}.hbp", target/f"output/H{hill}.hbp")
                with (cr/"pw0.run").open() as control, (target/"watershed.log").open("w") as log:
                    subprocess.run([args.candidate_watershed.resolve()], cwd=cr, env=env,
                                   stdin=control, stdout=log, stderr=subprocess.STDOUT,
                                   check=True, timeout=90)
                if "COMPLETED WATERSHED SIMULATION SUCCESSFULLY" not in (target/"watershed.log").read_text():
                    raise RuntimeError(f"incomplete candidate watershed {target}")
                print("Forest candidate", producer, case)
                compare_rust(target, lane)



if __name__ == "__main__":
    main()
