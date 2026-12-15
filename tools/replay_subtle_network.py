"""Replay the original 37-hill subtle-shipowner watershed from a local WEPPcloud archive."""
from convert_run import stage_control
import argparse
import csv
from datetime import date
import hashlib
import json
import math
from pathlib import Path
import shutil
import subprocess

from peak_series import comparison, rows
from replay_p1 import PIN, ROOT, stage_executable

SOURCE = Path("/wc1/runs/su/subtle-shipowner/wepp/runs")
INPUT_DIGEST = "e5d99cfb50fce701877d1775f402b4efa4aa3b735c1ae35518a46db13247ee1f"


def stage(source, destination, input_digest=INPUT_DIGEST):
    runs = destination / "runs"
    runs.mkdir(parents=True)
    (destination / "output").mkdir()
    inputs = []
    for path in sorted(source.iterdir()):
        if path.name.endswith((".err", ".dailyChemicals.txt", ".chemgraph.txt")):
            continue
        local = runs / path.name
        shutil.copyfile(path, local)
        inputs.append(f"{hashlib.sha256(local.read_bytes()).hexdigest()}  {path.name}\n")
    manifest = "".join(inputs).encode()
    (destination / "inputs.sha256").write_bytes(manifest)
    if hashlib.sha256(manifest).hexdigest() != input_digest:
        raise ValueError("local project inputs differ from the pinned archive")
    return runs


def reference(binary, deck, kind, log):
    with deck.open("rb") as control, log.open("wb") as stream:
        subprocess.run([binary], stdin=control, cwd=deck.parent, stdout=stream,
                       stderr=subprocess.STDOUT, check=True)
    if f"WEPP COMPLETED {kind} SIMULATION SUCCESSFULLY" not in log.read_text():
        raise ValueError(f"incomplete {kind} reference, see {log}")


def boundaries(runs, path):
    # Each original structure row gives the direct left, right and top hills.
    receivers = {}
    for element, line in enumerate((runs / "pw0.str").read_text().splitlines()[1:], 38):
        for hill in map(int, line.split()[1:4]):
            if hill:
                if hill in receivers:
                    raise ValueError(f"duplicate direct hillslope {hill}")
                receivers[hill] = element
    expected = {}
    for hill, element in receivers.items():
        with (runs.parent / f"output/H{hill}.wat.dat").open() as stream:
            for line in stream:
                v = line.split()
                if v and v[0].isdigit():
                    ofe, day, year = map(int, v[:3])
                    if ofe != 1:
                        raise ValueError("expected original single-OFE hillslopes")
                    # WSHPAS takes surface volume only for runoff >= 0.001 m.
                    runoff_mm = float(v[5])
                    key = (year, day, element, hill)
                    if key in expected:
                        raise ValueError(f"duplicate WAT key {key}")
                    expected[key] = runoff_mm * float(v[19]) / 1000 if runoff_mm >= 1 else 0.
    size = len(expected)
    wet = 0
    worst = (0., None)
    with path.open() as stream:
        for row in csv.DictReader(stream):
            key = tuple(int(row[name]) for name in ("year", "day", "element", "hill"))
            ref = expected.pop(key)
            surface = float(row["surface_m3"])
            if not math.isfinite(surface) or (surface > 0) != (ref > 0):
                raise ValueError(f"surface event classification differs for {key}")
            wet += surface > 0
            diff = abs(surface - ref)
            if diff > worst[0]:
                worst = (diff, key)
    if expected or size != 37 * (date(2001, 1, 1) - date(1986, 1, 1)).days:
        raise ValueError("incomplete hill or day keys")
    # WAT prints area to 0.01 m2 and Q to seven significant digits.
    if worst[0] > 0.002:
        raise ValueError(f"surface volume differs from WAT by {worst}")
    return dict(hill_days=size, surface_events=wet, max_surface_delta_m3=worst)


def extract_binaries(forest, dest):
    for name in ("wepp_261207_hill", "wepp_261207"):
        binary = dest / name
        with binary.open("wb") as stream:
            subprocess.run(["git", "-C", forest, "show", f"{PIN}:release/{name}"],
                           stdout=stream, check=True)
        binary.chmod(0o755)


def stage_watershed_engines(forest, destination, candidate):
    extract_binaries(forest, destination)
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=ROOT, check=True)
    rust = stage_executable(ROOT / "target/release/wepp-forest-rs", destination / "wepp-forest-rs")
    consumers = {"release": destination / "wepp_261207"}
    if candidate:
        consumers["candidate"] = stage_executable(candidate.resolve(), destination / "candidate-wepp")
    paths = {"rust": rust, "forest_hillslope": destination / "wepp_261207_hill", **consumers}
    manifest = {role: {"name": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
                for role, path in paths.items()}
    (destination / "executables.json").write_text(json.dumps(manifest, indent=2) + "\n")
    return rust, consumers


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--source", type=Path, default=SOURCE)
    parser.add_argument("--candidate-watershed", type=Path)
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    runs = stage(args.source, dest)
    rust, consumers = stage_watershed_engines(args.forest, dest, args.candidate_watershed)
    for hill in range(1, 38):
        reference(dest / "wepp_261207_hill", runs / f"p{hill}.run", "HILLSLOPE",
                  dest / f"p{hill}.log")
    deck = runs / "pw0.run"
    reference(dest / "wepp_261207", deck, "WATERSHED", dest / "pw0.log")
    boundary = dest / "boundary.csv"
    with boundary.open("wb") as stream:
        subprocess.run([rust, "pass-boundary", stage_control(deck)], stdout=stream, check=True)
    report = boundaries(runs, boundary)
    with (dest / "output/ebe_pw0.txt").open() as stream:
        events = [line.split() for line in stream if line.split() and line.split()[0].isdigit()]
    if len(events) != 5479 or any(row[-1] != "52" for row in events):
        raise ValueError("incomplete Forest outlet dates or incorrect outlet element")
    report.update(reference_days=len(events), positive_outflow_days=sum(float(r[4]) > 0 for r in events),
                  printed_export_kg=round(sum(float(r[6]) for r in events), 2))
    for producer in ("forest", "rust"):
        folder = dest if producer == "forest" else dest / producer
        if producer == "rust":
            rust_runs = stage(args.source, folder)
            errors = {}
            for hill in range(1, 38):
                path = folder / f"output/H{hill}.hbp"
                with path.open("wb") as stream:
                    result = subprocess.run([rust, "write-pass", stage_control(rust_runs / f"p{hill}.run"), str(hill)],
                                            stdout=stream, stderr=subprocess.PIPE, text=True)
                if result.returncode:
                    path.unlink()
                    errors[hill] = result.stderr.strip()
            if errors:
                report[producer] = dict(pass_production_failures=errors)
                continue
        routed = folder / "routed"
        subprocess.run([rust, "watershed", stage_control(folder / "runs/pw0.run"), routed], check=True)
        report[producer] = {}
        if producer == "forest":
            # QINF on 1992/268 used the 2337.30005 m connected path at
            # element 52. Candidate WSHCHR prints the resulting volumes.
            anchor = next(row for row in rows(routed / "chanwb.out")
                          if row[:4] == ["1992", "268", "52", "15"])
            outflow, loss = float(anchor[5]), float(anchor[8])
            if abs(outflow - 24.24) > 0.02 or abs(loss - 1.35) > 0.02:
                raise ValueError(f"connected channel recession changed on 1992/268: {anchor}")
        for name, binary in consumers.items():
            if producer == "forest" and name == "release":
                native = dest
            else:
                native = folder / name
                native_runs = stage(args.source, native)
                for hill in range(1, 38):
                    pass_file = f"output/H{hill}.hbp"
                    shutil.copyfile(folder / pass_file, native / pass_file)
                reference(binary.resolve(), native_runs / "pw0.run", "WATERSHED", native / "pw0.log")
            report[producer][name] = comparison(routed, native, date(1986,1,1), date(2001,1,1), 52, 15)
    (dest / "result.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report))


if __name__ == "__main__":
    main()
