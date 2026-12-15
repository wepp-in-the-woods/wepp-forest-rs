"""Replay original WEPPcloud hillslopes and the archived Charleston roads benchmark."""
from convert_run import stage_control
import argparse
import csv
from datetime import date, timedelta
import hashlib
import json
from math import fsum
from pathlib import Path
import shutil
import signal
import subprocess
import tempfile

from replay_m3 import FIELDS as M3_FIELDS, records
from replay_p1 import BINARY, PIN, ROOT, stage_executable

FIELDS = {
    **M3_FIELDS,
    "daily": [*M3_FIELDS["daily"], ("liquid_input_mm", "RM", .00501)],
    "element": [*M3_FIELDS["element"], ("precipitation_mm", "Precip", .00051)],
}

SUPPORT = "chan.inp chntyp.txt gwcoeff.txt pmetpara.txt snow.txt wepp_ui.txt".split()
# Project, hillslope, first calendar year, duration, OFEs, archived support.
P325 = "srivas42_claustrophobic_shortcut_p325"
MIXED_PIN = "b84898a8f992a818bf0a4fcc82d6610329b4bcb0"
# Complete source tree identities from the selected Forest commit.
MIXED_TREES = {"src": "253001bd1e0ae799e4d55ad466abe7179046f7de",
               "fpm-src": "12a3cfed1b3e0f6a05554f8f38adddf65c9c4952"}
MIXED_BINARY_SHA256 = "0bbcd01bc1418954f2ca5af5e946c8e86f0b7f91fe07909e21f3bcbcea1db502"
CHARLESTON = "roads_native_accounting/watchlist/roads-broad-charleston_cap"
MIXED_SNOW_PROJECTS = {P325, CHARLESTON}
CASES = [
    ("delicate_game_pw0", 165, 1, 3, 1, SUPPORT),
    ("srivas42_claustrophobic_shortcut_p326", 326, 2020, 6, 1, []),
    (P325, 325, 2020, 6, 5, []),
    ("dumbfounded_patentee_p962", 962, 2008, 17, 1, []),
    ("srivas42_claustrophobic_shortcut_p26", 26, 2020, 6, 5, []),
    ("up_pedantry_h5", 5, 2020, 6, 3, SUPPORT),
    (CHARLESTON, 1, 1, 16, 3, SUPPORT + ["tc.txt"]),
]
EXTENSIONS = {"daily": "wat", "element": "element", "outlet": "ebe"}


def forest_records(path, mode, start, count):
    def key(row):
        if mode == "daily":
            when = date(int(row["Y"]), 1, 1) + timedelta(days=int(row["J"]) - 1)
        else:
            when = date(start + int(row.get("YYYY", row.get("year"))) - 1,
                        int(row.get("MM", row.get("mo"))), int(row.get("DD", row.get("day"))))
        return when.isoformat(), int(row.get("OFE", count))

    with path.open() as stream:
        header = next(line.split() for line in stream if line.lstrip().startswith(("OFE ", "day mo")))
        rows = (dict(zip(header, parts, strict=True)) for line in stream
                if (parts := line.split()) and parts[0].isdigit())
        return records(rows, key, [v[1] for v in FIELDS[mode]])


def water_history(forest_path, rust_path):
    """Compare physical fluxes in mm/OFE and track the balance visible in each output."""
    def summarize(rows):
        prior = {}
        totals = {}
        flux = {}
        for key, precip, inputs, exports, soil, snow, ep, evap, deep in rows:
            day, ofe = key
            flux[key] = (ep, evap, deep)
            store = soil + snow
            # Starting stores and interception carry are absent from the CSV.
            # Difference end-of-day soil + snow stores from the second day.
            if ofe in prior:
                state = totals[ofe]
                delta = store - prior[ofe]
                residual = precip + inputs - exports - delta
                state["soil_snow_change_mm"] += delta
                state["signed_residual_mm"] += residual
                if abs(residual) > abs(state["largest_daily_residual_mm"][1]):
                    state["largest_daily_residual_mm"] = [day, residual]
            else:
                totals[ofe] = dict(soil_snow_change_mm=0., signed_residual_mm=0.,
                                   largest_daily_residual_mm=[None, 0.])
            prior[ofe] = store
        return totals, flux

    def native(stream):
        header = next(line.split() for line in stream if line.lstrip().startswith("OFE "))
        for line in stream:
            values = line.split()
            if not values or not values[0].isdigit():
                continue
            row = dict(zip(header, values, strict=True))
            key = (date(int(row["Y"]), 1, 1) + timedelta(days=int(row["J"])-1), int(row["OFE"]))
            ep, es, er, deep = (float(row[name]) for name in ("Ep", "Es", "Er", "Dp"))
            imports = fsum(float(row[name]) for name in ("Irr", "SubRIn", "UpStrmQ"))
            exports = fsum(float(row[name]) for name in ("QOFE", "latqcc", "Tile")) + ep + es + er + deep
            yield (key[0].isoformat(), key[1]), float(row["P"]), imports, exports, float(row["SoilWaterTotal"]), float(row["Snow-Water"]), ep, es + er, deep

    def port(stream, start):
        for row in csv.DictReader(stream):
            day = date(start + int(row["simulation_year"]) - 1, 1, 1) + timedelta(days=int(row["julian_day"])-1)
            ep, evap, deep = (float(row[name]) for name in ("transpiration_mm", "evaporation_mm", "deep_percolation_mm"))
            imports = float(row["subsurface_runon_mm"]) + float(row["surface_runon_mm"])
            exports = float(row["qofe_mm"]) + float(row["lateral_flow_mm"]) + float(row.get("tile_mm", 0)) + ep + evap + deep
            yield (day.isoformat(), int(row["ofe"])), float(row["precipitation_mm"]), imports, exports, float(row["soil_water_total_mm"]), float(row["snow_water_mm"]), ep, evap, deep

    with forest_path.open() as stream:
        reference, native_flux = summarize(native(stream))
    start = date.fromisoformat(min(native_flux)[0]).year
    with rust_path.open() as stream:
        actual, rust_flux = summarize(port(stream, start))
    if rust_flux.keys() != native_flux.keys():
        return {"status": "incomplete daily keys"}
    largest = {}
    for i, name in enumerate(("transpiration_mm", "soil_and_residue_evaporation_mm", "deep_percolation_mm")):
        worst = max(native_flux, key=lambda key: abs(rust_flux[key][i] - native_flux[key][i]))
        largest[name] = (worst, rust_flux[worst][i], native_flux[worst][i])
    return dict(forest=reference, rust=actual, largest=largest)


def compare(mode, actual, reference):
    missing = sorted(reference.keys() - actual.keys())
    extra = sorted(actual.keys() - reference.keys())
    shared = sorted(reference.keys() & actual.keys())
    summary = dict(rust=len(actual), forest=len(reference), missing=missing, extra=extra,
                   largest={}, first=None)
    differences = []
    for key in missing:
        differences.append((key, "missing Rust key", None, None))
    for key in extra:
        differences.append((key, "extra Rust key", None, None))
    for col, (field, _, tolerance) in enumerate(FIELDS[mode]):
        if shared:
            worst = max(shared, key=lambda key: abs(actual[key][col] - reference[key][col]))
            summary["largest"][field] = (worst, actual[worst][col], reference[worst][col])
        for key in shared:
            if abs(actual[key][col] - reference[key][col]) > tolerance:
                differences.append((key, field, actual[key][col], reference[key][col]))
                break
    summary["first"] = min(differences, default=None)
    return summary


def replay(case, work, forest, rust, extract):
    project, number, start, years, count, support = case
    runs = work/"forest/runs"
    runs.mkdir(parents=True)
    output = work/"forest/output"
    output.mkdir()
    source = f"tests/fixtures/{project}/runs"
    deck = f"p{number}.run"
    inputs = [f"p{number}.{ext}" for ext in ("run", "cli", "man", "slp", "sol")] + support
    for name in inputs:
        extract(f"{source}/{name}", runs/name)
    rust_runs = work/"rust/runs"
    shutil.copytree(runs, rust_runs)
    (work/"rust/output").mkdir()
    result = dict(source=source, inputs=inputs, comparison={},
                  kind="roads benchmark" if project == CHARLESTON else "original project")
    with (runs/deck).open() as control, (work/"forest.log").open("w") as log:
        ref = subprocess.run([forest], cwd=runs, stdin=control, stdout=log, stderr=subprocess.STDOUT)
    log = (work/"forest.log").read_text()
    completed = ref.returncode == 0 and "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" in log
    result["forest_exit"] = ref.returncode
    if not completed:
        result["status"] = "reference failure"
        result["forest_signature"] = next((s for s in log.splitlines() if "signal" in s or "runtime error" in s),
                                          log.strip().splitlines()[-1] if log.strip() else "")
    first = []
    for mode, ext in EXTENSIONS.items():
        reference = None
        if completed:
            reference = forest_records(output/f"H{number}.{ext}.dat", mode, start, count)
            if mode == "daily":
                begin = date(start, 1, 1)
                expected = {((begin + timedelta(days=i)).isoformat(), ofe)
                            for i in range((date(start+years, 1, 1)-begin).days)
                            for ofe in range(1, count+1)}
                if reference.keys() != expected:
                    raise ValueError(f"{project} incomplete Forest daily keys")
            result["comparison"][mode] = {"forest": len(reference)}
        # Gather reference event counts even following an intake failure.
        if "rust_signature" in result:
            continue
        path = work/f"{mode}.csv"
        with path.open("w") as stream:
            proc = subprocess.run([rust, "run", stage_control(rust_runs/deck), "--output", mode], cwd=rust_runs,
                                  stdout=stream, stderr=subprocess.PIPE, text=True)
        if proc.returncode:
            result["rust_signature"] = proc.stderr.strip()
            result["rust_exit"] = proc.returncode
            result.setdefault("status", "first unsupported path")
            continue
        if reference is None:
            continue

        def key(row):
            when = date(start + int(row["simulation_year"]) - 1, 1, 1)
            when += timedelta(days=int(row["julian_day"])-1)
            return when.isoformat(), int(row.get("ofe", count))

        with path.open() as stream:
            actual = records(csv.DictReader(stream), key, [v[0] for v in FIELDS[mode]])
        if project == CHARLESTON and mode == "daily":
            q = [field[0] for field in FIELDS[mode]].index("runoff_mm")
            native_wet, rust_wet = ({key for key, row in table.items() if row[q] > 0.}
                                    for table in (reference, actual))
            result["positive_ofe_runoff"] = dict(forest=len(native_wet), rust=len(rust_wet),
                missing=sorted(native_wet-rust_wet), extra=sorted(rust_wet-native_wet))
        if project in MIXED_SNOW_PROJECTS and mode == "daily":
            columns = [column[1] for column in FIELDS[mode]]
            def pair(day, ofe, name):
                return [rows[day, ofe][columns.index(name)] for rows in (actual, reference)]
            if project == P325:
                result["mixed_snow_rain_mm"] = {
                    str(ofe): pair("2020-01-31", ofe, "RM") for ofe in (4, 5)
                }
                result["may_11_ofe5_mm"] = {
                    "opening_snow": pair("2022-05-10", 5, "Snow-Water"),
                    "closing_snow": pair("2022-05-11", 5, "Snow-Water"),
                    "precipitation": pair("2022-05-11", 5, "P"),
                    "liquid": pair("2022-05-11", 5, "RM"),
                    "closing_soil": pair("2022-05-11", 5, "SoilWaterTotal"),
                }
            else:
                result["dry_receiver_runoff_mm"] = {
                    day: pair(day, 2, "Q") for day in ("0002-12-17", "0016-03-01")
                }
                result["year9_day60_liquid_mm"] = {
                    str(ofe): pair("0009-03-01", ofe, "RM") for ofe in (1, 2, 3)
                }
        if mode == "daily":
            result["water_history"] = water_history(output/f"H{number}.{ext}.dat", path)
        comparison = compare(mode, actual, reference)
        result["comparison"][mode] = comparison
        if comparison["first"]:
            first.append((*comparison["first"], mode))
    if first:
        result["first"] = min(first)
    result.setdefault("status", "first material divergence" if first else "completed and compared")
    return result


def validate(cases, require_complete):
    """Check fixed reference histories and Rust controls while allowing new completions."""
    expected_counts = {
        "delicate_game_pw0": (1095, 72, 0),
        "srivas42_claustrophobic_shortcut_p326": (2192, 151, 7),
        "srivas42_claustrophobic_shortcut_p325": (10960, 1810, 233),
        "dumbfounded_patentee_p962": (6210, 408, 0),
        Path(CHARLESTON).name: (17532, 2394, 441),
    }
    for name, expected in expected_counts.items():
        case = cases[name]
        actual = tuple(case["comparison"].get(mode, {}).get("forest") for mode in EXTENSIONS)
        if actual != expected or case["forest_exit"]:
            raise ValueError(f"{name}: expected Forest daily/element/outlet {expected}, got {actual}")

    # Maximum absolute residual over every archived ELEMENT key. Includes
    # late return (2020/032), connected melt (2020/040), equivalent-plane
    # HDRIVE (2021/261), and the shortened infiltration front (2023/308).
    p325 = cases["srivas42_claustrophobic_shortcut_p325"]["comparison"]["element"]
    for field, tolerance in (("peak_mm_h", .00054), ("sed_leave_kg_m", .00078)):
        key, actual, reference = p325["largest"][field]
        if abs(actual - reference) > tolerance:
            raise ValueError(f"P325 {field} regression at {key}: {actual} vs {reference}")

    # The EBE report prints outlet delivery to 0.1 kg/m. Mixed rain and
    # WATBAL return on 10/229 drive detachment across the connected group.
    road = cases[Path(CHARLESTON).name]
    events = road["positive_ofe_runoff"]
    if events["forest"] != 654 or events["missing"] or events["extra"]:
        raise ValueError(f"Charleston positive OFE runoff keys: {events}")
    for day, expected in (("0002-12-17", .4612187), ("0016-03-01", 6.297779)):
        if any(abs(value - expected) > .00005 for value in road["dry_receiver_runoff_mm"][day]):
            raise ValueError(f"Charleston OFE 2 runoff on {day}: {road['dry_receiver_runoff_mm'][day]}")
    charleston = road["comparison"]["outlet"]
    key, actual, reference = charleston["largest"]["sed_delivery_kg_m"]
    if abs(actual - reference) > .05001:
        raise ValueError(f"Charleston outlet sediment at {key}: {actual} vs {reference} kg/m")

    h5 = cases["up_pedantry_h5"]
    if h5["forest_exit"] != -signal.SIGFPE or "SIGFPE" not in h5.get("forest_signature", ""):
        raise ValueError("H5: expected pinned Forest SIGFPE")

    case = cases[P325]
    for project in MIXED_SNOW_PROJECTS:
        if cases[Path(project).name]["reference"]["commit"] != MIXED_PIN:
            raise ValueError(f"{project} requires the local winter-release comparator")
    charleston = cases[Path(CHARLESTON).name]
    for ofe, expected in (("1", 35.50), ("2", 51.80), ("3", 51.80)):
        pair = charleston["year9_day60_liquid_mm"][ofe]
        if any(abs(value - expected) > .00501 for value in pair):
            raise ValueError(f"Charleston year 9 day 60 OFE {ofe} liquid (Rust, Forest): {pair}")
    for ofe, expected in (("4", 2.53), ("5", 6.39)):
        if any(abs(value - expected) > .00501 for value in case["mixed_snow_rain_mm"][ofe]):
            raise ValueError(f"P325 liquid input on 2020-01-31 OFE {ofe}")
    release = case["may_11_ofe5_mm"]
    for field, expected in (("opening_snow", 6.14), ("closing_snow", 0.), ("precipitation", 2.50),
                            ("liquid", 8.64), ("closing_soil", 947.13)):
        if any(abs(value - expected) > .00501 for value in release[field]):
            raise ValueError(f"P325 2022-05-11 {field} (Rust, Forest): {release[field]}")
    for rain, opening, closing, liquid in zip(release["precipitation"], release["opening_snow"],
                                               release["closing_snow"], release["liquid"], strict=True):
        if abs(rain + opening - closing - liquid) > .020001:
            raise ValueError("P325 OFE 5 snow release lost before water balance")

    for name in {"delicate_game_pw0", "srivas42_claustrophobic_shortcut_p325",
                 "srivas42_claustrophobic_shortcut_p326", "dumbfounded_patentee_p962", Path(CHARLESTON).name, *require_complete}:
        case = cases[name]
        if "rust_signature" in case or case["status"] == "reference failure":
            raise ValueError(f"{name}: comparison incomplete: {case.get('rust_signature', case['status'])}")
        for mode in EXTENSIONS:
            comp = case["comparison"][mode]
            if comp["missing"] or comp["extra"]:
                raise ValueError(f"{name}: {mode} key regression")

    p165 = cases["delicate_game_pw0"]["comparison"]
    for mode, field in (("daily", "runoff_mm"), ("element", "sed_leave_kg_m"),
                        ("element", "precipitation_mm")):
        _, actual, reference = p165[mode]["largest"][field]
        if actual != reference:
            raise ValueError(f"P165: {field} regression: {actual} vs {reference}")
    _, actual, reference = p165["daily"]["largest"]["soil_water_total_mm"]
    if abs(actual - reference) > 0.00505:
        raise ValueError(f"P165: soil water exceeds observed 0.00505 mm envelope")


def mixed_binary(repo, destination, supplied):
    binary = destination/"wepp_mixed_snow_hill"
    if supplied:
        shutil.copyfile(supplied, binary)
        digest = hashlib.sha256(binary.read_bytes()).hexdigest()
        if digest != MIXED_BINARY_SHA256:
            raise ValueError(f"Unexpected mixed-snow executable SHA-256 {digest}")
    else:
        command = ["git", "-C", repo, "archive", PIN, *MIXED_TREES]
        with tempfile.TemporaryDirectory(dir=destination) as folder:
            archive = Path(folder)/"source.tar"
            with archive.open("wb") as stream:
                subprocess.run(command, stdout=stream, check=True)
            subprocess.run(["tar", "-xf", archive, "-C", folder], check=True)
            git = ["git", "-C", folder]
            subprocess.run([*git, "init", "--quiet"], check=True)
            subprocess.run([*git, "apply", ROOT/"tools/p325-local-winter-water.patch"], check=True)
            subprocess.run([*git, "add", "--force", *MIXED_TREES], check=True)
            root_tree = subprocess.check_output([*git, "write-tree"], text=True).strip()
            for name, expected in MIXED_TREES.items():
                tree = subprocess.check_output([*git, "rev-parse", f"{root_tree}:{name}"], text=True).strip()
                if tree != expected:
                    raise ValueError(f"{name}: reconstructed tree differs from {MIXED_PIN}: {tree}")
            with (destination/"mixed-snow-build.log").open("w") as log:
                subprocess.run(["make", "-C", Path(folder)/"src", "-j8", "FC=/usr/bin/gfortran",
                                "wepp_hill"], stdout=log, stderr=subprocess.STDOUT, check=True)
            shutil.copyfile(Path(folder)/"src/wepp_hill", binary)
    binary.chmod(0o755)
    return binary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path, help="fresh scratch directory")
    parser.add_argument("--rust", type=Path, default=ROOT/"target/release/wepp-forest-rs")
    parser.add_argument("--mixed-snow-hill", type=Path, help="verified b84898a hillslope executable; default builds from pinned source")
    parser.add_argument("--validate", action="store_true", help="check reference histories and passing Rust controls")
    parser.add_argument("--require-complete", action="append", default=[],
                        choices=[Path(c[0]).name for c in CASES],
                        help="also require complete Rust output keys for this case (repeatable)")
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True)
    rust = stage_executable(args.rust.resolve(strict=True), dest / "wepp-forest-rs")

    def extract(path, target):
        with target.open("wb") as stream:
            subprocess.run(["git", "-C", args.forest, "show", f"{PIN}:{path}"], stdout=stream, check=True)

    binary = dest/BINARY
    extract(f"release/{BINARY}", binary)
    binary.chmod(0o755)
    selected = mixed_binary(args.forest, dest, args.mixed_snow_hill)
    report = dict(archive_pin=PIN, forest_pin=PIN, forest_binary=BINARY,
                  forest_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                  rust_sha256=hashlib.sha256(rust.read_bytes()).hexdigest(), cases={})
    report["mixed_snow_reference"] = {
        "commit": MIXED_PIN, "source_trees": MIXED_TREES,
        "origin": "verified executable" if args.mixed_snow_hill else "rebuilt from archived sources and pinned patch",
    }
    for case in CASES:
        name = Path(case[0]).name
        mixed = case[0] in MIXED_SNOW_PROJECTS
        ref = selected if mixed else binary
        result = replay(case, dest/name, ref, rust, extract)
        result["reference"] = {"commit": MIXED_PIN if mixed else PIN,
                               "binary": ref.name, "sha256": hashlib.sha256(ref.read_bytes()).hexdigest()}
        report["cases"][name] = result
        print(name, result["status"], result.get("first", result.get("rust_signature", "")), flush=True)
    (dest/"report.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.validate or args.require_complete:
        validate(report["cases"], args.require_complete)


if __name__ == "__main__":
    main()
