"""Compare the prepared Forest surface routine with complete Rust event histories."""
import argparse
import csv
import math
import os
from pathlib import Path
import shutil
import subprocess
import tomllib

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]


def instrument(work):
    shutil.copytree(ROOT / "src", work / "src")
    for name in ("Cargo.toml", "Cargo.lock", "third_party", "examples"):
        (work / name).symlink_to(ROOT / name)
    wq = work / "src/continuous/wq"
    for name, probes in {
        "mod.rs": [
            ("species[0].surface = litter.n();", '0 {} {:.17e}", i+1, surface as f64 * 10000.'),
            ("state.crop(", '1 {} {} {julian}", i+1, d.year'),
            ("litter.finish(&key", '9"'),
        ],
        "surface.rs": [
            ("for event in events {", '2 {activity:.17e} {:.17e} {:.17e} {:.17e}", n.soil[0].mobile, n.soil[0].ammonium, n.soil[0].active'),
            ("if fraction == 0.", '3 {fraction:.17e}"'),
            ("let f = proportion((a - b) as f64, a as f64);", '4 {f:.17e}"'),
            ("let dry = dry as f64 * 10000.;", '5 {dry:.17e}"'),
            ("let f = proportion(b as f64, a as f64);", '6 {f:.17e}"'),
            ("self.react(activity, n);", '7 {:.17e} {:.17e} {:.17e}", n.soil[0].mobile, n.soil[0].ammonium, n.soil[0].active'),
            ("self.day.returned = self.add(dry, n);", '8 {dry:.17e} {n:.17e}"'),
        ],
    }.items():
        path = wq / name
        src = path.read_text()
        for anchor, probe in probes:
            if src.count(anchor) != 1:
                raise ValueError(anchor)
            trace = 'eprintln!("F ' + probe + ');\n'
            src = src.replace(anchor, anchor + trace if probe[0] in "4567" else trace + anchor)
        path.write_text(src)
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=work, check=True,
                   env=dict(os.environ, CARGO_TARGET_DIR=str(work / "target")))


def compare(work, folder, stem, count):
    output = work / (folder.name + ".csv")
    runs = folder / "runs"
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    config = runs / "experiment.wq"
    env.update(WEPP_WQ_CONFIG=str(config), WEPP_WQ_SURFACE_FILE=str(output),
               WEPP_WQ_BUDGET_FILE=str(output.with_suffix(".ledger")))
    run = subprocess.run([work / "target/release/wepp-forest-rs", "run", stem + ".run"],
                         cwd=runs, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if run.returncode:
        raise RuntimeError(run.stderr[-1000:])
    if output.read_bytes() != (folder / "surface.csv").read_bytes():
        raise ValueError("instrumentation changed the Rust result")
    p = tomllib.loads(config.read_text())["denitrification"]["surface"]
    data = " ".join(map(str, [count, p["carbon_fraction"], p["nitrogen_fraction"],
                              p["fast_c_fraction"], p["fast_n_fraction"], p["turnover_rate"]]))
    data += "\n" + "".join(s[2:] for s in run.stderr.splitlines(True) if s.startswith("F "))
    trace = work / (folder.name + ".trace")
    trace.write_text(data)
    result = subprocess.check_output([work / "driver"], text=True, input=data)
    peak = 0.
    with output.open() as stream:
        rows = csv.DictReader(stream)
        for number, (row, line) in enumerate(zip(rows, result.splitlines(), strict=True), 1):
            values = line.split()
            key = [row[x] for x in ("ofe", "year", "julian_day")]
            if values[:3] != key:
                raise ValueError((values[:3], key))
            for field, v in zip(rows.fieldnames[6:-2], values[3:], strict=True):
                a, b = float(row[field]), float(v)
                if not math.isclose(a, b, rel_tol=1e-12, abs_tol=1e-12):
                    raise ValueError((folder.name, key, field, a, b))
                peak = max(peak, abs(a-b))
    print(folder.name, number, peak)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("library", "replay", "scratch"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    work = args.scratch.resolve()
    work.mkdir()
    lib = args.library.resolve()
    subprocess.run(["gfortran", "-std=f2008", "-fcheck=all", "-ffpe-trap=invalid,zero,overflow",
                    "-I", lib, "-J", work, HERE / "forest_wq_surface.f90", HERE / "driver.f90",
                    lib / "libweppwq.a", "-o", work / "driver"], check=True)
    instrument(work)
    for name, stem in (("annual", "p1"), ("silage", "p1"), ("multi", "p11"),
                       ("indian_spray", "p2"), ("pullman-soiln", "p2"), ("wilke-season", "p2")):
        compare(work, args.replay.resolve() / name, stem, 3 if name == "multi" else 1)
