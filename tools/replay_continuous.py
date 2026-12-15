"""Replay both continuous hillslopes from pinned inputs and compare daily WAT rows."""
from convert_run import stage_control
import argparse
import ast
import csv
import math
import re
import subprocess
from pathlib import Path

from replay_p1 import BINARY, FIXTURE, PIN, ROOT

# Forest WAT f7.2/f10.2: half a displayed unit, plus 1e-5 mm for REAL arithmetic.
# Q is e15.7. Use the M1 solver tolerance (five 1e-8 m bracket widths).
FIELDS = {
    "precipitation_mm": ("P", 0.00501),
    "runoff_mm": ("Q", 0.00005),
    "snow_water_mm": ("Snow-Water", 0.00501),
    "lateral_flow_mm": ("latqcc", 0.00501),
    "soil_water_total_mm": ("SoilWaterTotal", 0.00501),
}
FLUXES = {"precipitation_mm", "runoff_mm", "lateral_flow_mm"}


def keyed(rows, key_names, fields):
    result = {}
    for row in rows:
        key = tuple(int(row[f]) for f in key_names)
        if key in result:
            raise ValueError(f"duplicate OFE/year/day {key}")
        values = {name: float(row[column]) for name, column in fields.items()}
        if not all(map(math.isfinite, values.values())):
            raise ValueError(f"non-finite value on {key}: {values}")
        result[key] = values
    expected = {(1, year, day) for year in range(1, 4) for day in range(1, 366)}
    if result.keys() != expected:
        raise ValueError(f"unexpected date coverage, first differences {sorted(result.keys() ^ expected)[:8]}")
    return result


def read_wat(path):
    lines = iter(path.read_text().splitlines())
    header = next(line.split() for line in lines if line.lstrip().startswith("OFE "))
    rows = (dict(zip(header, line.split(), strict=True)) for line in lines
            if line.split() and line.split()[0].isdigit())
    return keyed(rows, ("OFE", "Y", "J"), {k: v[0] for k, v in FIELDS.items()})


def compare(rust, forest):
    print("field                  tol mm     max abs mm  year/day    sum(R-F) mm    first outside tolerance (Rust, Forest)")
    matched = True
    for name, (_, tol) in FIELDS.items():
        delta = {k: rust[k][name] - forest[k][name] for k in sorted(forest)}
        peak = max(delta, key=lambda k: abs(delta[k]))
        first = next((k for k in delta if abs(delta[k]) > tol), None)
        cumulative = f"{math.fsum(delta.values()):.9g}" if name in FLUXES else "—"
        detail = (f"{first[1]}/{first[2]} ({rust[first][name]:.9g}, {forest[first][name]:.9g})"
                  if first else "none")
        print(f"{name:21} {tol:9g} {abs(delta[peak]):14.9g}  {peak[1]}/{peak[2]:<4} {cumulative:>15}    {detail}")
        matched &= first is None
    positive = lambda rows: {k for k, v in rows.items() if v["runoff_mm"] > 0}
    different = sorted(positive(rust) ^ positive(forest))
    print(f"Positive-Q date differences: {len(different)}, first {different[:1]}")
    for label, rows in (("Rust", rust), ("Forest", forest)):
        q = [v["runoff_mm"] for v in rows.values()]
        print(f"{label} Q: {sum(v > 0 for v in q)} positive days, {math.fsum(q):.9f} mm sum, {max(q):.9g} mm maximum")
    return matched and not different


def day94(trace, actual):
    # Entering operands from the independent M1 probe in examples/p23-day94/state.rs.
    meta, state, *table = trace.read_text().splitlines()
    melt = ast.literal_eval(meta.split("=", 1)[1])
    interception, ks, suction, layers = re.fullmatch(
        r"interception_m=(\S+) ks_m_s=(\S+) suction_m=(\S+) layers_ul_ice_st_m=(.*)", state
    ).groups()
    print(f"P23 year 1/day 94, maximum hourly WINTER error {max(abs(a-b)*1000 for a,b in zip(melt, [0.]*17+[8.39999993e-4]*5+[0.]*2, strict=True)):.9g} mm")
    mass = 7.13440999e-2 * 10000
    ref_interception = 0.300031900 * (0.000627*mass - 3.73349e-8*mass**2)/1000
    print(f"interception m {interception} / {ref_interception:.10g}, Ks m/s {ks} / 2.77777783e-8, suction m {suction} / 1.57977771e-2 (Rust / capture)")
    print(f"top two [UL, ice, ST] m {ast.literal_eval(layers)[:2]} / [[0.0384590589, 0, 0], [0.0384590589, 0, 0.00360649545]]")
    case = ROOT / "examples/p23-day94"
    maximum = 0.
    with (case/"intervals.csv").open() as src:
        for a, b in zip(csv.DictReader(table), csv.DictReader(src), strict=True):
            if abs(float(a["time_s"])-float(b["time_s"])) > 0.0001:
                raise ValueError(f"P23 day 94 interval time mismatch: {a} vs {b}")
            for col in ("liquid_m", "infiltration_m", "excess_m"):
                err = abs(float(a[col]) - float(b[col])) * 1000
                if not math.isfinite(err):
                    raise ValueError(f"nonfinite interval error: {a}")
                maximum = max(maximum, err)
    with (case/"daily.csv").open() as src:
        ref = next(csv.DictReader(src))
    print(f"maximum interval depth error {maximum:.9g} mm, storm {actual['storm_runoff_mm']} / {ref['storm_mm']} mm, Q {actual['runoff_mm']} / {ref['wat_q_mm']} mm")
    if max(maximum, abs(actual["storm_runoff_mm"]-float(ref["storm_mm"])),
           abs(actual["runoff_mm"]-float(ref["wat_q_mm"]))) > 0.00005:
        raise ValueError("P23 continuous day 94 event regression")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("forest", type=Path)
    parser.add_argument("destination", type=Path, help="new directory for isolated runs")
    parser.add_argument("--require-match", action="store_true", help="fail if any daily field exceeds tolerance")
    args = parser.parse_args()
    dest = args.destination.resolve()
    dest.mkdir(parents=True, exist_ok=False)

    def extract(path, target):
        with target.open("wb") as out:
            subprocess.run(["git", "-C", args.forest, "show", f"{PIN}:{path}"], stdout=out, check=True)

    binary = dest/BINARY
    extract(f"release/{BINARY}", binary)
    binary.chmod(0o755)
    subprocess.run(["cargo", "build", "--locked", "--release"], cwd=ROOT, check=True)
    passed = True
    for n in (1, 23):
        work = dest/f"p{n}"
        runs = work/"runs"
        runs.mkdir(parents=True)
        (work/"output").mkdir()
        deck = f"p{n}.run"
        for name in ([f"p{n}.{ext}" for ext in ("run", "slp", "cli", "sol", "man")]
                     + "chan.inp chntyp.txt gwcoeff.txt pmetpara.txt snow.txt wepp_ui.txt".split()):
            extract(f"{FIXTURE}/{name}", runs/name)
        with (runs/deck).open() as control, (work/"forest.log").open("w") as log:
            subprocess.run([binary], cwd=runs, stdin=control, stdout=log, stderr=subprocess.STDOUT, check=True)
        if "WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY" not in (work/"forest.log").read_text():
            raise ValueError(f"incomplete reference run {n}")
        with (work/"rust.csv").open("w") as out, (work/"trace.txt").open("w") as trace:
            subprocess.run([ROOT/"target/release/wepp-forest-rs", "run", stage_control(runs/deck), "--trace", "1", "94"],
                           cwd=ROOT, stdout=out, stderr=trace, check=True)
        with (work/"rust.csv").open() as src:
            reader = csv.DictReader(src)
            rust = keyed(reader, ("ofe", "simulation_year", "julian_day"), {s:s for s in reader.fieldnames[3:]})
        forest = read_wat(work/f"output/H{n}.wat.dat")
        print(f"\nP{n}: {len(rust)} daily rows, OFE 1, years 1–3, days 1–365")
        passed &= compare(rust, forest)
        if n == 23:
            day94(work/"trace.txt", rust[1,1,94])
    if args.require_match and not passed:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
