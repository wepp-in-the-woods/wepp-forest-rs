"""Replay archived WEPPcloud P1 hillslopes. Run after cargo build --release --locked.

python3 tools/replay_local.py ../wepp-forest /tmp/new-local-replay

The source tree defaults to /wc1/runs. Each digest pins the sorted sha256sum
manifest for the original model and support files. Outputs go to fresh scratch.
"""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import subprocess

from replay_real import BINARY, PIN, ROOT, replay
from replay_p1 import stage_executable

COMMON_SUPPORT = "chan.inp chntyp.txt gwcoeff.txt pmetpara.txt wepp_ui.txt".split()
# Project, first calendar year, years, OFEs, additional files, input manifest digest.
CASES = [
    ("nonstop-shroud", 1990, 31, 1, ["snow.txt"],
     "e09689e2c68998a232c5e813297ab4ee371520ade79c9278db9a1439cc8607f2"),
    ("unwritten-default", 1983, 38, 1, [],
     "bc10c8d88e26fd1127780d78577f0e40a68690c48eee2b65fe8b513d1e768e22"),
    ("incorporate-cerebrum", 2002, 22, 1, ["tc.txt"],
     "777c8d2abf8b6ff21ad19b01a5f74adb45f2b632488d36dea17e000eacc9df82"),
    ("mdobre-arcane-conformation", 1980, 45, 1, ["snow.txt"],
     "7fcefc712e1bfb907541b87823e1975be1122d85d035b81d7c6a0bd8498b58af"),
    ("rlew-international-refuge", 2000, 6, 1, ["snow.txt"],
     "04a29cf509b7b6321101cfcbfe8f83b04bb5a0c6f602361a99a41a589308d44d"),
    ("subtle-shipowner", 1986, 15, 1,
     "crop cropReferenceNumbers.dat fert palouse.air pest tc.txt wq-selected-hillslopes.txt "
     "p1.chm p1.chmmgt p1.wq".split(),
     "06e5684a45c969ea2e35836e4948b757e0f3abfda26ae3f160810a99d72db6a7"),
    ("hand-to-mouth-drought", 1980, 45, 1, ["snow.txt", "tc.txt"],
     "928c3174848c1aa3fa707d17dd0fa312a7bdd320955959d937f3b0f2fa2fd6c4"),
    ("mdobre-foursquare-fovea", 2020, 6, 3, ["snow.txt", "tc.txt"],
     "e7d91a885716de4d5c5ade02aae6733de259614173dc30257d4755e5bc4345e4"),
]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path, help="Forest Git checkout containing the pinned release")
    parser.add_argument("destination", type=Path, help="fresh output directory")
    parser.add_argument("--archive", type=Path, default=Path("/wc1/runs"))
    parser.add_argument("--rust", type=Path, default=ROOT/"target/release/wepp-forest-rs")
    parser.add_argument("--validate", action="store_true",
                        help="require pinned Forest completions and supported Rust histories")
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True)
    rust = stage_executable(args.rust.resolve(strict=True), dest / "wepp-forest-rs")
    forest = dest/BINARY
    forest.write_bytes(subprocess.check_output(["git", "-C", args.forest, "show", f"{PIN}:release/{BINARY}"]))
    forest.chmod(0o755)
    report = dict(forest_pin=PIN, forest_sha256=sha256(forest.read_bytes()).hexdigest(),
                  rust_sha256=sha256(rust.read_bytes()).hexdigest(), cases={})
    for project, start, years, ofes, extras, digest in CASES:
        source = args.archive.resolve()/project[:2]/project/"wepp/runs"
        work = dest/project
        support = COMMON_SUPPORT + extras
        names = sorted([f"p1.{ext}" for ext in ("run", "cli", "man", "slp", "sol")] + support)
        try:
            files = {name: (source/name).read_bytes() for name in names}
        except FileNotFoundError as exc:
            result = dict(status="incomplete original input", missing=exc.filename)
        else:
            manifest = "".join(f"{sha256(data).hexdigest()}  {name}\n" for name, data in files.items())
            if sha256(manifest.encode()).hexdigest() != digest:
                raise ValueError(f"{project} archived inputs differ from {digest}")
            def extract(path, target):
                target.write_bytes(files[Path(path).name])
            result = replay((project, 1, start, years, ofes, support), work, forest, rust, extract)
            (work/"inputs.sha256").write_text(manifest)
        result.update(source=str(source), input_manifest_sha256=digest)
        report["cases"][project] = result
        print(project, result["status"], result.get("first", result.get("rust_signature", "")), flush=True)
    (dest/"report.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.validate:
        counts = {"nonstop-shroud": (11323, 914, 183),
                  "unwritten-default": (13880, 914, 2),
                  "incorporate-cerebrum": (8035, 1942, 1517),
                  "mdobre-arcane-conformation": (16437, 3192, 2242),
                  "rlew-international-refuge": (2192, 144, 0),
                  "hand-to-mouth-drought": (16437, 1287, 219),
                  "mdobre-foursquare-fovea": (6576, 603, 60),
                  "subtle-shipowner": (5479, 397, 39)}
        for name, expected in counts.items():
            case = report["cases"][name]
            for mode, n in zip(("daily", "element", "outlet"), expected, strict=True):
                comp = case.get("comparison", {}).get(mode, {})
                if comp.get("forest") != n:
                    raise ValueError(f"{name}: incomplete Forest {mode} history")
                if name != "subtle-shipowner" and (comp.get("rust") != n or comp["missing"] or comp["extra"]):
                    raise ValueError(f"{name}: Rust {mode} key regression")

        with (dest/"unwritten-default"/"daily.csv").open() as stream:
            start = next(csv.DictReader(stream))
        # Native first-day WAT prints 0.09 mm transpiration from established winter wheat.
        if abs(float(start["transpiration_mm"]) - 0.09) > 0.00501:
            raise ValueError("unwritten-default first-day winter crop transpiration regression")

        with (dest/"unwritten-default"/"element.csv").open() as stream:
            tilled = next(r for r in csv.DictReader(stream)
                          if r["simulation_year"] == "1" and r["julian_day"] == "244")
        if float(tilled["rill_width_m"]) != 0:
            raise ValueError("unwritten-default lost the September 1 tillage width reset")

        # The dated multi-OFE return-only event on 2020-01-11 prints 0.044 mm/h.
        # Check every element peak against the existing M3 comparison precision.
        peaks = report["cases"]["mdobre-foursquare-fovea"]["comparison"]["element"]["largest"]
        key, actual, reference = peaks["peak_mm_h"]
        if abs(actual - reference) > 0.00051:
            raise ValueError(f"mdobre element peak at {key}: {actual} vs {reference} mm/h")
        # P1 exercised both the pure return and mixed rain/return paths of MIXPEAK.
        with (dest/"hand-to-mouth-drought"/"element.csv").open() as stream:
            peaks = {(int(r["simulation_year"]), int(r["julian_day"])): float(r["peak_mm_h"])
                     for r in csv.DictReader(stream)}
        for day, expected in [((1, 9), 3.883), ((16, 10), 24.417),
                              ((42, 363), 22.054), ((44, 9), 5.254)]:
            if abs(peaks[day] - expected) > 0.00051:
                raise ValueError(f"hand-to-mouth-drought {day} peak {peaks[day]} mm/h")


if __name__ == "__main__":
    main()
