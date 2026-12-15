"""Extract the pinned P23 and P11 decks and compare daily, element and outlet output."""
from convert_run import stage_control
import argparse
import csv
from datetime import date, timedelta
import math
from pathlib import Path
import shutil
import subprocess

from replay_p1 import BINARY, FIXTURE, PIN, ROOT


FIELDS = {
    "daily": [("runoff_mm", "Q", .00005), ("qofe_mm", "QOFE", .00005),
              ("surface_runon_mm", "UpStrmQ", .00005), ("subsurface_runon_mm", "SubRIn", .00501),
              ("lateral_flow_mm", "latqcc", .00501), ("soil_water_total_mm", "SoilWaterTotal", .00501),
              ("snow_water_mm", "Snow-Water", .00501), ("precipitation_mm", "P", .00501)],
    "element": [("runoff_mm", "Runoff", .00051), ("peak_mm_h", "PeakRO", .00051),
                ("rill_width_m", "RilWid", .000501), ("sed_leave_kg_m", "SedLeave", .000501)],
    "outlet": [("runoff_mm", "Runoff", .05001), ("sed_delivery_kg_m", "Sed.Del", .05001)],
}


def records(rows, key, columns):
    result = {}
    for row in rows:
        index = key(row)
        values = [float(row[name]) for name in columns]
        if index in result or not all(map(math.isfinite, values)):
            raise ValueError(f"invalid record {index} {values}")
        result[index] = values
    return result


def compare(actual, reference, mode):
    missing = sorted(reference.keys() - actual.keys())
    extra = sorted(actual.keys() - reference.keys())
    print(f"{mode}: Rust {len(actual)}, Forest {len(reference)}, missing {len(missing)} {missing[:3]}, extra {len(extra)} {extra[:3]}")
    keys = sorted(actual.keys() & reference.keys())
    failures = []
    for col, (name, _, tolerance) in enumerate(FIELDS[mode]):
        largest = max(keys, key=lambda key: abs(actual[key][col] - reference[key][col]))
        first = next((key for key in keys if abs(actual[key][col] - reference[key][col]) > tolerance), None)
        print(f"  {name} max {abs(actual[largest][col]-reference[largest][col]):.9g} at {largest}")
        if first:
            failures.append((first, name, actual[first][col], reference[first][col]))
    if failures:
        print("  first material difference (date/OFE, field, Rust, Forest)", min(failures))
    return not (missing or extra or failures)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--require-match", action="store_true")
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True)
    git = ["git", "-C", args.forest]

    def extract(source, target):
        with target.open("wb") as stream:
            subprocess.run([*git, "show", f"{PIN}:{source}"], stdout=stream, check=True)

    binary = dest/BINARY
    extract(f"release/{BINARY}", binary)
    binary.chmod(0o755)
    subprocess.run(["cargo", "build", "--locked", "--release"], cwd=ROOT, check=True)
    passed = True
    for number, first_year, years, count in [(23, 1, 3, 1), (11, 2000, 16, 3)]:
        work = dest/f"p{number}"
        source = FIXTURE if number == 23 else "tests/fixtures/mofe_coefficient_ownership/default"
        runs = work/"forest/runs"
        runs.mkdir(parents=True)
        output = work/"forest/output"
        output.mkdir()
        names = subprocess.check_output([*git, "ls-tree", "--name-only", f"{PIN}:{source}"], text=True).splitlines()
        for name in names:
            if number == 11 or name.startswith("p23.") or name in ("chan.inp", "chntyp.txt", "gwcoeff.txt", "pmetpara.txt", "snow.txt", "wepp_ui.txt"):
                extract(f"{source}/{name}", runs/name)
        rust = work/"rust"
        shutil.copytree(runs, rust)
        deck = f"p{number}.run"
        with (runs/deck).open() as control, (work/"forest.log").open("w") as log:
            subprocess.run([binary], cwd=runs, stdin=control, stdout=log, stderr=subprocess.STDOUT, check=True)
        if "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" not in (work/"forest.log").read_text():
            raise ValueError(f"P{number} reference incomplete")
        print(f"P{number}")
        for mode, ext in [("daily", "wat"), ("element", "element"), ("outlet", "ebe")]:
            path = rust/f"{mode}.csv"
            with path.open("w") as stream:
                subprocess.run([ROOT/"target/release/wepp-forest-rs", "run", stage_control(rust/deck), "--output", mode], cwd=rust, stdout=stream, check=True)
            def rust_key(row):
                year = first_year + int(row["simulation_year"]) - 1
                when = date(year, 1, 1) + timedelta(days=int(row["julian_day"])-1)
                return when, int(row.get("ofe", count))
            with path.open() as stream:
                actual = records(csv.DictReader(stream), rust_key, [v[0] for v in FIELDS[mode]])
            lines = iter((output/f"H{number}.{ext}.dat").read_text().splitlines())
            header = next(line.split() for line in lines if line.lstrip().startswith(("OFE ", "day mo")))
            rows = (dict(zip(header, line.split(), strict=True)) for line in lines if line.split() and line.split()[0].isdigit())
            def forest_key(row):
                if mode == "daily":
                    when = date(int(row["Y"]), 1, 1) + timedelta(days=int(row["J"])-1)
                else:
                    when = date(first_year + int(row.get("YYYY",row.get("year"))) - 1,
                                int(row.get("MM",row.get("mo"))), int(row.get("DD",row.get("day"))))
                return when, int(row.get("OFE", count))
            reference = records(rows, forest_key, [v[1] for v in FIELDS[mode]])
            passed &= compare(actual, reference, mode)
            if mode == "daily":
                start = date(first_year,1,1)
                expected = {(start+timedelta(days=offset), ofe) for offset in range((date(first_year+years,1,1)-start).days)
                            for ofe in range(1,count+1)}
                if actual.keys()!=expected or reference.keys()!=expected:
                    raise ValueError("incomplete daily history")
            anchor = date(2013,9,28) if number==11 else date(3,6,2)
            for key in sorted(reference):
                if key[0]==anchor:
                    print(f"  {key} Rust {actual.get(key)} Forest {reference[key]}")
            if number==11 and mode=="element":
                for ofe in range(1,4):
                    key = (anchor,ofe)
                    if abs(actual[key][-1]-reference[key][-1]) > .000501:
                        raise ValueError(f"P11 sediment-transfer regression at OFE {ofe}")
            if number==11 and mode=="daily":
                for ofe in (2,3):
                    recv = actual[anchor,ofe]
                    send = actual[anchor,ofe-1]
                    if abs(send[1]-recv[2])>.00005 or abs(send[4]-recv[3])>.00501:
                        raise ValueError(f"P11 water-transfer regression at OFE {ofe}")
    if args.require_match and not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
