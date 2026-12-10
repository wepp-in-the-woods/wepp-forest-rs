"""Replay the local six-year Palouse harvest watershed with daily peak output."""
import argparse
from datetime import date
import json
from pathlib import Path
import shutil
import subprocess

from peak_series import comparison as compare_peaks
from replay_p1 import ROOT
from replay_subtle_network import extract_binaries, reference, stage

SOURCE = Path("/wc1/runs/pa/palouse-harvest-local-20261202/wepp/runs")
DIGEST = "eba24418ac0c1998040ccb4a06410b8a56beed22d26abc4f0abccdeb85f561be"


def comparison(rust, native):
    return compare_peaks(rust, native, date(2008, 1, 1), date(2014, 1, 1), 4, 1)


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
