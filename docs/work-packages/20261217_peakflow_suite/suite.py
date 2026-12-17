"""Manual investigation only. Stage 240 hillslope controls or explicitly replay them."""
import argparse
import csv
from datetime import date
import hashlib
import math
import os
import shutil
import statistics
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import stage_hillslope as archive
import subhourly

YEARS = 30
STEPS = (60, 5)


def records(path):
    with path.open(newline="") as stream:
        yield from csv.DictReader(stream)


def write(path, rows):
    with path.open("x", newline="") as stream:
        for i, row in enumerate(rows):
            if not i:
                writer = csv.DictWriter(stream, fieldnames=row, lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_weather(folder, year):
    """Compare every date, weather variable, hourly cumulative depth and daily total."""
    def daily(name, step):
        with (folder / name).open() as f:
            for _ in range(15):
                next(f)
            for line in f:
                row = line.split()
                if int(row[2]) >= year + YEARS:
                    break
                if not step:
                    yield row[:3], list(map(float, row[7:])), float(row[3]), []
                    continue
                points = [list(map(float, next(f).split())) for _ in range(int(row[3]))]
                depths = []
                for i, (hour, mm) in enumerate(points):
                    if hour != i * step / 60 or mm < (depths[-1] if depths else 0):
                        raise ValueError(f"{folder}/{name} invalid breakpoint on {row[:3]}")
                    depths.append(mm)
                yield row[:3], list(map(float, row[4:])), depths[-1] if depths else 0., depths

    for raw, coarse, fine in zip(daily("cligen.cli", None), daily("bp60.cli", 60),
                                 daily("bp5.cli", 5), strict=True):
        if raw[:3] != coarse[:3] or raw[:3] != fine[:3]:
            raise ValueError(f"{folder} daily forcing changed on {raw[0]}")
        per_hour = 60 // 5
        if len(coarse[3]) != (1 + math.ceil((len(fine[3]) - 1) / per_hour) if fine[3] else 0):
            raise ValueError(f"{folder} incompatible grids on {raw[0]}")
        for i, depth in enumerate(coarse[3]):
            if depth != fine[3][min(per_hour * i, len(fine[3]) - 1)]:
                raise ValueError(f"{folder} changed rain on {raw[0]} hour {i}")


def stage(out):
    inventory = list(records(archive.ROOT / "inventory.csv"))
    cases = HERE.parent / "20261214_disturbed_equifinality/cases.csv"
    forest = [r for r in records(cases) if r["vegetation"] == "forest"]
    base = next(r for r in inventory if r["run"] == "disturbed/p4/p4.run")
    template = archive.stage(base, out / "template").parent
    for station in records(HERE / "stations.csv"):
        folder = out / station["id"]
        row = inventory[int(station["id"]) - 1]
        if any(station[k] != row[k] for k in ("run", "station", "first_year")):
            raise ValueError(f"inventory changed for {station['run']}")
        source = archive.stage(row, folder / "source").with_suffix(".cli")
        shutil.copyfile(source, folder / "cligen.cli")
        if int(station["breakpoint"]):
            subprocess.run(["cargo", "run", "--quiet", "--release", "--locked", "--example",
                            "peakflow_climate", "--", source, folder, str(YEARS)], cwd=ROOT, check=True)
            verify_weather(folder, int(row["first_year"]))
        for name in ("pmetpara.txt", "gwcoeff.txt", "snow.txt", "wepp_ui.txt"):
            shutil.copyfile(template / name, folder / name)
        for c in forest:
            stem = "p" + c["id"]
            shutil.copyfile(template / "p4.slp", folder / (stem + ".slp"))
            shutil.copyfile(HERE / "profiles" / (stem + ".sol"), folder / (stem + ".sol"))
            management = "p" + str(1 + int(c["severity"])) + ".man"
            shutil.copyfile(HERE / "profiles" / management, folder / (stem + ".man"))
            modes = ["cligen"]
            if int(station["breakpoint"]) and c["texture"] == "clay loam":
                modes.extend(["bp60", "bp5"])
            for mode in modes:
                climate = folder / (mode + ".cli")
                control = folder / f"{stem}-{mode}.toml"
                control.write_text(f'''schema = "wepp-forest-hillslope-runfile-v1"
run_name = "{control.stem}"
unit_system = "metric"
hillslope_id = {c["id"]}
water_balance = "hourly"
years = {YEARS}

[inputs]
management = "{stem}.man"
slope = "{stem}.slp"
climate = "{climate.name}"
soil = "{stem}.sol"
pmetpara = "pmetpara.txt"
gwcoeff = "gwcoeff.txt"

[inputs.snow]
rst = 0.0
newsnw = 100.0
ssd = 250.0

[outputs]
format = "parquet"
''')
                yield dict(id=station["id"], station=row["station"], first_year=row["first_year"],
                           profile=c["id"], severity=c["severity"], texture=c["texture"],
                           climate=mode, control=control.relative_to(out).as_posix(),
                           climate_sha256=digest(climate))


def require_manual():
    # Keep this investigation out of generic test, release and build entry points.
    if __name__ != "__main__" or any(os.getenv(k) for k in ("CI", "GITHUB_ACTIONS", "PYTEST_CURRENT_TEST")):
        raise SystemExit("Use suite.py directly for manual investigations outside CI and test runners.")


def replay(out, jobs):
    require_manual()
    from event_report import report

    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    diagnostic, key = subhourly.build(revision)
    # Production builds from the local checkout. Compare every daily history to HEAD.
    production = subhourly.cargo_binary(ROOT, ROOT / "target", "wepp-forest-rs")
    (out / "version.txt").write_text(f"source={revision}\ndiagnostic={key}\n")
    env = subhourly.model_environment()

    def run(case):
        deck = out / case["control"]
        d = deck.with_suffix("")
        d.mkdir()
        with (d / "daily.csv").open("x") as stdout, (d / "model.log").open("x") as stderr:
            subprocess.run([production, "run", deck], cwd=d, env=env,
                           stdout=stdout, stderr=stderr, check=True)
        year = int(case["first_year"])
        expected = (date(year + YEARS, 1, 1) - date(year, 1, 1)).days
        with (d / "daily.csv").open() as daily:
            if sum(1 for _ in daily) != expected + 1:
                raise ValueError(f"{deck} incomplete production history")
        for step in STEPS:
            target = d / str(step)
            target.mkdir()
            with (target / "model.log").open("x") as stderr:
                subprocess.run([diagnostic, deck], cwd=target, stderr=stderr, check=True,
                               env=dict(env, DIAGNOSTIC_MINUTES=str(step)))
            if (target / "hourly.csv").read_bytes() != (d / "daily.csv").read_bytes():
                raise ValueError(f"{deck} changed daily state at {step} minutes")

    cases = list(records(out / "manifest.csv"))
    with ThreadPoolExecutor(jobs) as pool:
        list(pool.map(run, cases))
    write(out / "untimed.csv", (untimed(out, r) for r in cases if r["climate"] == "cligen"))
    write(out / "breakpoint.csv", (timed(out, r) for r in cases if r["climate"] == "bp60"))
    write(out / "routed.csv", (routed(out, r) for r in cases if r["climate"] != "cligen"))
    report(out, jobs)


def routed(out, case):
    """Compare two reporting intervals for the same breakpoint forcing."""
    d = (out / case["control"]).with_suffix("")
    hourly, fine = [records(d / str(step) / "comparison.csv") for step in STEPS]
    fixed = ("year", "julian_day", "ofe", "method", "runoff_mm", "hourly_peak_mm_h",
             "hourly_export_kg_m", "export_kg_m", "hourly_direct_peak_mm_h", "opening_mobile_mm", "closing_mobile_mm",
             "opening_mobile_kg_m", "closing_mobile_kg_m")
    ratios, exports = [], []
    days = 0
    for a, b in zip(hourly, fine, strict=True):
        if (any(a[k] != b[k] for k in fixed) or a["peak_mm_h"] != a["hourly_peak_mm_h"]
                or a["export_kg_m"] != a["hourly_export_kg_m"]):
            raise ValueError(f"{d} reporting changed history on {a['year']} day {a['julian_day']}")
        if a["method"] == "routed":
            days += 1
            exports.append(float(a["export_kg_m"]))
            if a["direct_peak_mm_h"] != a["hourly_direct_peak_mm_h"]:
                raise ValueError(f"{d} failed hourly direct control on {a['year']} day {a['julian_day']}")
            surface = float(a["direct_peak_mm_h"])
            if surface > 0:
                ratios.append(float(b["direct_peak_mm_h"]) / surface)
    return dict(id=case["id"], profile=case["profile"], severity=case["severity"],
                climate=case["climate"], routed_days=days, direct_days=len(ratios),
                median_direct_peak_ratio=statistics.median(ratios) if ratios else "",
                routed_export_kg_m=math.fsum(exports))


def untimed(out, case):
    d = (out / case["control"]).with_suffix("")
    ratios, hourly, five = [], [], []
    days = 0
    for r in records(d / "5/comparison.csv"):
        days += 1
        if r["method"] == "refined":
            ratios.append(float(r["peak_mm_h"]) / float(r["hourly_peak_mm_h"]))
            hourly.append(float(r["hourly_export_kg_m"]))
            five.append(float(r["export_kg_m"]))
    return dict(id=case["id"], profile=case["profile"], severity=case["severity"],
                days=days, eligible=len(ratios), median_peak_ratio=statistics.median(ratios) if ratios else "",
                eligible_hourly_kg_m=math.fsum(hourly), eligible_5min_kg_m=math.fsum(five))


def timed(out, case):
    """Both peak columns report hourly means. Only the rain input grid changes."""
    d = (out / case["control"]).with_suffix("")
    pair = [records(d.with_name(f"p{case['profile']}-bp{step}") / "daily.csv") for step in STEPS]
    totals = dict(id=case["id"], profile=case["profile"], severity=case["severity"], days=0)
    fields = ("runoff_mm", "sed_leave_kg_m", "peak_mm_h")
    for a, b in zip(*pair, strict=True):
        if any(a[k] != b[k] for k in ("ofe", "simulation_year", "julian_day")):
            raise ValueError(f"{d} date mismatch")
        totals["days"] += 1
        for step, row in zip(STEPS, (a, b)):
            for field in fields:
                k = f"bp{step}_{field}"
                prev = totals.get(k, 0.)
                value = float(row[field])
                totals[k] = max(prev, value) if field == "peak_mm_h" else prev + value
    return totals


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("output", type=Path, help="new scratch directory")
    parser.add_argument("--manual-run", action="store_true", help="run the 240 controls and report five-minute event activity")
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be positive")
    require_manual()
    out = args.output.resolve()
    out.mkdir(parents=True)
    write(out / "manifest.csv", stage(out))
    if args.manual_run:
        replay(out, args.jobs)
    print(out)
