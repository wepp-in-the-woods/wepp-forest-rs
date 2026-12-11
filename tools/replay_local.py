"""Replay archived WEPPcloud hillslopes. Run after cargo build --release --locked.

python3 tools/replay_local.py ../wepp-forest /tmp/new-local-replay

The source tree defaults to /wc1/runs. Each digest pins the sorted sha256sum
manifest for the original model and support files. Outputs go to fresh scratch.
"""
import argparse
import csv
from hashlib import sha256
import json
import os
import shutil
import tempfile
from pathlib import Path
import subprocess

from replay_real import BINARY, MIXED_PIN, MIXED_TREES, PIN, ROOT, mixed_binary, replay
from replay_p1 import stage_executable

SNOWMELT_PIN = "1ae4b17f0fa0d945b4b853ddbb7586feef9d5630"

COMMON_SUPPORT = "chan.inp chntyp.txt gwcoeff.txt pmetpara.txt wepp_ui.txt".split()
# Project, hillslope number, first calendar year, years, OFEs, additional files, input manifest digest.
CASES = [
    ("apochromatic-eelgrass", 23, 2020, 3, 1, ["snow.txt"],
     "ac4b186fe28be09dbbbc1b0f8ef1b4be641dcd69f707a695e89da37cb5185536"),
    ("srivas42-polymorphous-wok", 36, 2007, 16, 1, ["snow.txt"],
     "21edb1f2420abf218b040797c3044823f79fee322818e564e0f5f7831540e986"),
    ("backward-susurration", 1, 2020, 3, 1, ["snow.txt"],
     "bc6dc8e12704f70bcacce156031790363a90d6733bc637d7f36ecfdc3f208c96"),
    ("doubting-miscarriage", 1, 2020, 3, 1, ["snow.txt"],
     "fa17e4564bc0cfeaad67f68c7e367eedea53a6c9a712d383f127824008f6f466"),
    ("addicted-reservist", 1, 1, 100, 1, ["tc.txt"],
     "cfe55615fbef2782c4817111872b73743b0a756aa4803a904ad1b8d2e8f97a79"),
    ("shut-chlorofluorocarbon", 1, 1990, 21, 1, ["snow.txt", "tc.txt"],
     "4b91afe98253b67ce71bb84374d5e408b9a57f912ba557048e7326e6680452cb"),
    ("warming-championship", 1, 1980, 24, 1, ["snow.txt", "tc.txt", "phosphorus.txt"],
     "6ac8ef01112f64e87d513aea971669501de069901865b635cbe9589fec846c0a"),
    ("barred-pro", 1, 1986, 39, 1, ["snow.txt", "tc.txt"],
     "e934fbf062c917987b4e3ae9d00dff65773af9307841131020016c51bf20bc55"),
    ("declassified-ruse", 22, 1, 30, 1, ["tc.txt"],
     "d1e3c045e11a51cc970e4844bd2153af7a4774c70bdc5b0a40f60156b389c5ea"),
    ("august-settler", 130, 1980, 44, 1, ["snow.txt"],
     "deeb1ee9317739fcb38745780a14a8a91fd54e6ecb72ccab2292531e21032b5d"),
    ("plastic-bundling", 1, 1, 120, 1, ["snow.txt", "tc.txt"],
     "b3d7e68684de63fb9709d2f7f8a38d59d6519be0037155fe719feec538193c89"),
    ("awake-versatility", 1, 1986, 35, 2, ["tc.txt"],
     "5ab63e5b23d455ee5d93c1c53f9384dbb4667b45bb18a173f864ca0df7196ffc"),
    ("equestrian-bonheur", 10, 2002, 22, 5, ["tc.txt"],
     "5bf0a5c81f02cfa46c441c5fe20e27c9eac7df2bfba72a6b6a1325968ba1dd4f"),
    ("nonstop-shroud", 1, 1990, 31, 1, ["snow.txt"],
     "e09689e2c68998a232c5e813297ab4ee371520ade79c9278db9a1439cc8607f2"),
    ("unwritten-default", 1, 1983, 38, 1, [],
     "bc10c8d88e26fd1127780d78577f0e40a68690c48eee2b65fe8b513d1e768e22"),
    ("incorporate-cerebrum", 1, 2002, 22, 1, ["tc.txt"],
     "777c8d2abf8b6ff21ad19b01a5f74adb45f2b632488d36dea17e000eacc9df82"),
    ("mdobre-arcane-conformation", 1, 1980, 45, 1, ["snow.txt"],
     "7fcefc712e1bfb907541b87823e1975be1122d85d035b81d7c6a0bd8498b58af"),
    ("rlew-international-refuge", 1, 2000, 6, 1, ["snow.txt"],
     "04a29cf509b7b6321101cfcbfe8f83b04bb5a0c6f602361a99a41a589308d44d"),
    ("subtle-shipowner", 1, 1986, 15, 1,
     "crop cropReferenceNumbers.dat fert palouse.air pest tc.txt wq-selected-hillslopes.txt "
     "p1.chm p1.chmmgt p1.wq".split(),
     "06e5684a45c969ea2e35836e4948b757e0f3abfda26ae3f160810a99d72db6a7"),
    ("hand-to-mouth-drought", 1, 1980, 45, 1, ["snow.txt", "tc.txt"],
     "928c3174848c1aa3fa707d17dd0fa312a7bdd320955959d937f3b0f2fa2fd6c4"),
    ("mdobre-foursquare-fovea", 1, 2020, 6, 3, ["snow.txt", "tc.txt"],
     "e7d91a885716de4d5c5ade02aae6733de259614173dc30257d4755e5bc4345e4"),
    ("clogging-starch", 11, 2000, 16, 3, ["snow.txt", "tc.txt"],
     "ceda1c82faf0dace0b309f335f8539ff1ff8d59a96069e2313ba54857380337c"),
    ("meaningful-starvation", 35, 1, 100, 5, ["snow.txt", "tc.txt"],
     "9d61938bc7bc987934be81c6972e20c3d4fe848752beedb64638df30ab93a29f"),
]


def validate_arcane_events(element_csv):
    # Forest b25af23d8 ELEMENT output for 1983-09-01 and 2014-02-13.
    expected = {(4, 244): ("sed_leave_kg_m", "4.764"),
                (35, 44): ("runoff_mm", "2.944")}
    with element_csv.open() as stream:
        for row in csv.DictReader(stream):
            key = int(row["simulation_year"]), int(row["julian_day"])
            if key in expected:
                field, printed = expected.pop(key)
                if format(float(row[field]), ".3f") != printed:
                    raise ValueError(f"mdobre-arcane-conformation {key} {field}: "
                                     f"{row[field]} vs Forest {printed}")
    if expected:
        raise ValueError(f"missing mdobre-arcane-conformation events: {sorted(expected)}")


def validate_equestrian_snow_release(daily_csv):
    # March 8–9, 2023: the bare first OFE receives rain while all four
    # downstream packs empty. Each OFE routes its own released water.
    with daily_csv.open() as stream:
        rows = {(int(r["julian_day"]), int(r["ofe"])): r for r in csv.DictReader(stream)
                if r["simulation_year"] == "22" and r["julian_day"] in {"67", "68"}}
    for ofe, expected_snow in enumerate((0., 1.19, 1.47, 1.01, 0.94), start=1):
        before, event = rows[67, ofe], rows[68, ofe]
        opening = float(before["snow_water_mm"])
        if (abs(opening - expected_snow) > .00501 or float(event["snow_water_mm"]) != 0.
                or float(event["precipitation_mm"]) != 1.
                or abs(float(event["liquid_input_mm"]) - (1. + opening)) > 1e-5):
            raise ValueError(f"equestrian-bonheur P10 lost local rain or snowmelt on OFE {ofe}")
    if abs(float(rows[68, 5]["runoff_mm"]) - 0.6801084) > .00005:
        raise ValueError("equestrian-bonheur P10 runoff on March 9 differs from corrected Forest")


def validate_equestrian_return_flow_peak(element_csv):
    # P10, December 9, 2004. Local excess is retained on the surface.
    # All five connected OFEs use the final plane's 8.8-hour duration.
    expected = {1: (5.455, .482), 2: (5.528, 11.151), 3: (5.616, 36.048),
                4: (5.677, 69.539), 5: (5.706, 113.105)}
    with element_csv.open() as stream:
        for row in csv.DictReader(stream):
            if (row["simulation_year"], row["julian_day"]) != ("3", "344"):
                continue
            ofe = int(row["ofe"])
            peak, sediment = expected.pop(ofe)
            if (float(row["storm_runoff_mm"]) != 0.
                    or abs(float(row["peak_mm_h"]) - peak) > .00051
                    or abs(float(row["sed_leave_kg_m"]) - sediment) > .000501):
                raise ValueError(f"equestrian-bonheur December 9 return-flow peak or sediment on OFE {ofe}")
    if expected:
        raise ValueError(f"missing equestrian-bonheur December 9 OFEs: {sorted(expected)}")


def validate_tahoe_snow(daily_csv):
    # The archived density is above the pack ceiling. The first snowfall
    # still adds exactly its precipitation depth in water equivalent.
    expected = {(1, 7): ("snow_water_mm", 1., 1e-5),
                (37, 290): ("runoff_mm", 20.45136, .00005)}
    with daily_csv.open() as stream:
        for row in csv.DictReader(stream):
            key = int(row["simulation_year"]), int(row["julian_day"])
            if key in expected:
                field, value, tolerance = expected.pop(key)
                if abs(float(row[field]) - value) > tolerance:
                    raise ValueError(f"Tahoe P130 {key} {field} differs from corrected Forest")
    if expected:
        raise ValueError(f"missing Tahoe P130 days: {sorted(expected)}")


def build_snowmelt_reference(repo, dest):
    # Includes the snowfall density and wind-height corrections.
    with tempfile.TemporaryDirectory(dir=dest) as tmp:
        with tempfile.TemporaryFile() as archive:
            subprocess.run(["git", "-C", repo, "archive", SNOWMELT_PIN, "src", "fpm-src"],
                           stdout=archive, check=True)
            archive.seek(0)
            subprocess.run(["tar", "-xf", "-", "-C", tmp], stdin=archive, check=True)
        src = Path(tmp) / "src"
        with (dest / "snowmelt-build.log").open("w") as log:
            subprocess.run(["make", "-C", src, "-j8", "FC=/usr/bin/gfortran", "wepp_hill"],
                           env={**os.environ, "PATH": "/usr/bin:/bin:" + os.environ["PATH"]},
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        return Path(shutil.copy2(src / "wepp_hill", dest / "wepp_snowmelt_hill"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path, help="Forest Git checkout containing the pinned release")
    parser.add_argument("destination", type=Path, help="fresh output directory")
    parser.add_argument("--archive", type=Path, default=Path("/wc1/runs"))
    parser.add_argument("--rust", type=Path, default=ROOT/"target/release/wepp-forest-rs")
    parser.add_argument("--mixed-snow-hill", type=Path, help="pinned b84898a hillslope for P35; defaults to a verified source build")
    parser.add_argument("--validate", action="store_true",
                        help="require pinned Forest completions and supported Rust histories")
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True)
    rust = stage_executable(args.rust.resolve(strict=True), dest / "wepp-forest-rs")
    forest = dest/BINARY
    forest.write_bytes(subprocess.check_output(["git", "-C", args.forest, "show", f"{PIN}:release/{BINARY}"]))
    forest.chmod(0o755)
    mixed = mixed_binary(args.forest, dest, args.mixed_snow_hill)
    snowmelt = build_snowmelt_reference(args.forest, dest)
    references = dict.fromkeys(
        ("august-settler", "plastic-bundling", "addicted-reservist",
         "shut-chlorofluorocarbon", "warming-championship", "barred-pro",
         "apochromatic-eelgrass", "srivas42-polymorphous-wok",
         "backward-susurration", "doubting-miscarriage"),
        (snowmelt, SNOWMELT_PIN),
    )
    references["meaningful-starvation"] = (mixed, MIXED_PIN)
    report = dict(forest_pin=PIN, mixed_snow_reference=dict(commit=MIXED_PIN, source_trees=MIXED_TREES), forest_sha256=sha256(forest.read_bytes()).hexdigest(),
                  rust_sha256=sha256(rust.read_bytes()).hexdigest(), cases={})
    for project, hill, start, years, ofes, extras, digest in CASES:
        reference, commit = references.get(project, (forest, PIN))
        source = args.archive.resolve()/project[:2]/project/"wepp/runs"
        work = dest/project
        support = COMMON_SUPPORT + extras
        names = sorted([f"p{hill}.{ext}" for ext in ("run", "cli", "man", "slp", "sol")] + support)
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
            result = replay((project, hill, start, years, ofes, support), work, reference, rust, extract)
            (work/"inputs.sha256").write_text(manifest)
        result["reference"] = dict(commit=commit, binary=reference.name,
                                   sha256=sha256(reference.read_bytes()).hexdigest())
        result.update(source=str(source), hillslope=hill, input_manifest_sha256=digest)
        report["cases"][project] = result
        print(project, result["status"], result.get("first", result.get("rust_signature", "")), flush=True)
    (dest/"report.json").write_text(json.dumps(report, indent=2) + "\n")
    if args.validate:
        counts = {"apochromatic-eelgrass": (1096, 219, 159),
                  "srivas42-polymorphous-wok": (5844, 644, 277),
                  "backward-susurration": (1096, 72, 0),
                  "doubting-miscarriage": (1096, 72, 0),
                  "addicted-reservist": (36524, 2493, 100),
                  "shut-chlorofluorocarbon": (7670, 504, 0),
                  "warming-championship": (8766, 780, 221),
                  "barred-pro": (14245, 1144, 222),
                  "declassified-ruse": (10957, 729, 9),
                  "august-settler": (16071, 1081, 29),
                  "plastic-bundling": (43829, 2951, 75),
                  "awake-versatility": (25568, 1694, 7),
                  "equestrian-bonheur": (40175, 12800, 2180),
                  "clogging-starch": (17532, 1413, 94),
                  "meaningful-starvation": (182620, 21320, 1999),
                  "nonstop-shroud": (11323, 914, 183),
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
                # Subtle P1 is replayed against the dated release. The corrected
                # herbicide schedule removes four event dates and adds two.
                if name == "subtle-shipowner" and mode in ("element", "outlet"):
                    expected_missing = {"1989-02-21", "1995-12-30", "1996-01-21", "1996-01-23"}
                    expected_extra = {"1989-02-23", "1997-01-18"}
                    if (comp.get("rust") != n - 2 or
                            {day for day, _ in comp["missing"]} != expected_missing or
                            {day for day, _ in comp["extra"]} != expected_extra):
                        raise ValueError(f"{name}: corrected herbicide {mode} keys changed")
                elif comp.get("rust") != n or comp["missing"] or comp["extra"]:
                    raise ValueError(f"{name}: Rust {mode} key regression")

        validate_tahoe_snow(dest/"august-settler"/"daily.csv")
        validate_equestrian_return_flow_peak(dest/"equestrian-bonheur"/"element.csv")
        validate_equestrian_snow_release(dest/"equestrian-bonheur"/"daily.csv")
        validate_arcane_events(dest/"mdobre-arcane-conformation"/"element.csv")

        p35 = dest/"meaningful-starvation"
        if report["cases"]["meaningful-starvation"]["reference"]["commit"] != MIXED_PIN:
            raise ValueError("P35 requires the OFE-local winter comparator")
        # On 1/104 OFE 3 is bare. OFE 4 releases its own snow before WATBAL.
        with (p35/"daily.csv").open() as stream:
            melt = next(row for row in csv.DictReader(stream) if row["simulation_year"] == "1"
                        and row["julian_day"] == "104" and row["ofe"] == "4")
        if abs(float(melt["liquid_input_mm"]) - 62.87) > .00501:
            raise ValueError("P35 lost local melt on year 1/day 104")
        with (p35/"element.csv").open() as stream:
            # ELEMENT rounds peak (mm/h) and sediment leaving (kg/m) to three decimals.
            expected = {(2, 184, 3): (0.044, 0.), (54, 209, 1): (0.131, 0.001),
                        (54, 209, 3): (0.044, 0.)}
            for row in csv.DictReader(stream):
                key = tuple(int(row[field]) for field in ("simulation_year", "julian_day", "ofe"))
                if key in expected:
                    peak, sediment = expected.pop(key)
                    if (abs(float(row["peak_mm_h"]) - peak) > .00051 or
                            abs(float(row["sed_leave_kg_m"]) - sediment) > .000501):
                        raise ValueError(f"meaningful-starvation P35 {key}: group-ending peak or sediment differs")
            if expected:
                raise ValueError(f"missing P35 element records: {sorted(expected)}")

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
        # OFE 1's last slope station is 0.9999. Using 1.0 in PROFIL gave
        # 15.818127 mm at OFE 3 on 2024-01-27 (Forest 15.81427 mm).
        daily = report["cases"]["mdobre-foursquare-fovea"]["comparison"]["daily"]["largest"]
        key, actual, reference = daily["qofe_mm"]
        if abs(actual - reference) > 0.0001:
            raise ValueError(f"mdobre runoff leaving OFE at {key}: {actual} vs {reference} mm")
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
