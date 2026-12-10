"""Replay original WEPPcloud hillslopes and the archived Charleston roads benchmark."""
import argparse
import csv
from datetime import date, timedelta
import hashlib
import json
from pathlib import Path
import shutil
import signal
import subprocess

from replay_m3 import FIELDS as M3_FIELDS, records
from replay_p1 import BINARY, PIN, ROOT

FIELDS = {
    **M3_FIELDS,
    "daily": [*M3_FIELDS["daily"], ("liquid_input_mm", "RM", .00501)],
    "element": [*M3_FIELDS["element"], ("precipitation_mm", "Precip", .00051)],
}

SUPPORT = "chan.inp chntyp.txt gwcoeff.txt pmetpara.txt snow.txt wepp_ui.txt".split()
# Project, hillslope, first calendar year, duration, OFEs, archived support.
CHARLESTON = "roads_native_accounting/watchlist/roads-broad-charleston_cap"
CASES = [
    ("delicate_game_pw0", 165, 1, 3, 1, SUPPORT),
    ("srivas42_claustrophobic_shortcut_p326", 326, 2020, 6, 1, []),
    ("srivas42_claustrophobic_shortcut_p325", 325, 2020, 6, 5, []),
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
            proc = subprocess.run([rust, "run", deck, "--output", mode], cwd=rust_runs,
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
        if number == 325 and mode == "daily" and project == "srivas42_claustrophobic_shortcut_p325":
            # On the first mixed snow/bare date, CONTIN carries WARAIN from
            # the bare upstream plane across the two snow-covered planes.
            field = next(i for i, column in enumerate(FIELDS[mode]) if column[1] == "RM")
            result["mixed_snow_rain_mm"] = {
                str(ofe): [values[("2020-01-31", ofe)][field] for values in (actual, reference)]
                for ofe in (4, 5) if ("2020-01-31", ofe) in actual
            }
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

    h5 = cases["up_pedantry_h5"]
    if h5["forest_exit"] != -signal.SIGFPE or "SIGFPE" not in h5.get("forest_signature", ""):
        raise ValueError("H5: expected pinned Forest SIGFPE")

    mixed = cases["srivas42_claustrophobic_shortcut_p325"].get("mixed_snow_rain_mm", {})
    if len(mixed) != 2 or any(abs(a - b) > .00501 for a, b in mixed.values()):
        raise ValueError(f"P325 liquid input on January 31, 2020 differs from Forest: {mixed}")

    for name in {"delicate_game_pw0", "srivas42_claustrophobic_shortcut_p325",
                 "srivas42_claustrophobic_shortcut_p326", "dumbfounded_patentee_p962", *require_complete}:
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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path, help="fresh scratch directory")
    parser.add_argument("--rust", type=Path, default=ROOT/"target/release/wepp-forest-rs")
    parser.add_argument("--validate", action="store_true", help="check reference histories and passing Rust controls")
    parser.add_argument("--require-complete", action="append", default=[],
                        choices=[Path(c[0]).name for c in CASES],
                        help="also require complete Rust output keys for this case (repeatable)")
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True)
    rust = args.rust.resolve(strict=True)

    def extract(path, target):
        with target.open("wb") as stream:
            subprocess.run(["git", "-C", args.forest, "show", f"{PIN}:{path}"], stdout=stream, check=True)

    binary = dest/BINARY
    extract(f"release/{BINARY}", binary)
    binary.chmod(0o755)
    report = dict(forest_pin=PIN, forest_binary=BINARY,
                  forest_sha256=hashlib.sha256(binary.read_bytes()).hexdigest(),
                  rust_sha256=hashlib.sha256(rust.read_bytes()).hexdigest(), cases={})
    for case in CASES:
        name = Path(case[0]).name
        result = replay(case, dest/name, binary, rust, extract)
        report["cases"][name] = result
        print(name, result["status"], result.get("first", result.get("rust_signature", "")), flush=True)
    (dest/"report.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.validate or args.require_complete:
        validate(report["cases"], args.require_complete)


if __name__ == "__main__":
    main()
