"""Capture B2 pipe decisions only in a scratch build. Check every step with Forest."""
import argparse
import csv
from datetime import date, timedelta
import os
from pathlib import Path
import shutil
import struct
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
CALL = "        let result = super::tile::drain(&mut profile, pipe, hours);"
BEFORE = """
        assert_eq!(profile.len(), 8);
        eprint!("{hours} {} {} {} {}", pipe.depth, pipe.capacity_per_day, pipe.diameter, pipe.spacing);
        for l in &profile {
            eprint!(" {} {} {} {} {} {} {}",l.bottom,l.thickness,l.storage,l.ice,l.field_capacity,l.coca,l.conductivity);
        }
        eprint!(" |");
        for l in &profile {
            let threshold = (l.field_capacity + (1.-l.coca)*l.thickness - l.ice).max(0.);
            eprint!(" {}", l.storage - threshold);
        }
"""
AFTER = """
        eprint!(" | {} {}",result.depth,result.saturated_thickness);
        for l in &profile {eprint!(" {}",l.storage);}
        eprintln!();
"""


def single(values):
    # Both languages emit round-trip decimals for single precision.
    return struct.unpack("10f", struct.pack("10f", *values))


def check(mode, replay, work, env, depth=1., spacing=10., binaries=None):
    binaries = binaries or work
    folder = replay / mode
    steps = 24 if mode == "hourly" else 1
    trace = work / (mode + ".log")
    with trace.open("x") as log:
        run = subprocess.run([binaries / "target/release/wepp-forest-rs", "run", folder / "runs/p2.run"],
                             stdout=subprocess.PIPE, stderr=log, env=env, check=True)
    assert run.stdout == (folder / "daily.csv").read_bytes()
    inputs = work / (mode + ".in")
    with trace.open() as stream, inputs.open("x") as out:
        for line in stream:
            print(line.split("|")[0], file=out)
    outputs = work / (mode + ".out")
    with inputs.open() as stream, outputs.open("x") as out:
        subprocess.run([binaries / "reference"], stdin=stream, stdout=out, check=True)
    with trace.open() as stream, outputs.open() as ref, (work / (mode + ".csv")).open("x") as out:
        writer = csv.writer(out)
        writer.writerow(["date", "step", "tile_mm", "ice_mm", *[f"excess_{j}_mm" for j in range(1, 9)]])
        count = 0
        for i, (line, native) in enumerate(zip(stream, ref, strict=True)):
            day = date(2014, 1, 1) + timedelta(days=i // steps)
            step = i % steps + 1
            state, margins, rust = [list(map(float, field.split())) for field in line.split("|")]
            assert state[:5] == [24 / steps, depth, .02, .10, spacing]
            expected = single(map(float, native.split()))
            assert single(rust) == expected, (day, step, rust, expected)
            writer.writerow([day, step, rust[0]*1000, sum(state[8::7])*1000,
                             *(x*1000 for x in margins)])
            count += 1
        assert count == 1826*steps
        print(mode, count, "matched fluxes, closing saturated thicknesses and all eight liquid stocks")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("forest", "replay", "scratch"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    work = args.scratch.resolve()
    work.mkdir()
    for name in ("examples", "src", "third_party"):
        shutil.copytree(ROOT / name, work / name)
    for name in ("Cargo.toml", "Cargo.lock"):
        shutil.copy(ROOT / name, work)
    soil = work / "src/continuous/soil.rs"
    source = soil.read_text()
    assert source.count(CALL) == 1
    soil.write_text(source.replace(CALL, BEFORE + CALL + AFTER))
    env = {k: v for k, v in os.environ.items() if not k.startswith("WEPP_WQ_")}
    env["CARGO_TARGET_DIR"] = str(work / "target")
    subprocess.run(["cargo", "build", "--release", "--locked"], cwd=work, env=env, check=True)
    src = args.forest.resolve() / "src"
    subprocess.run(["gfortran", "-mcmodel=medium", "-std=legacy", "-ffixed-line-length-none",
                    "-I", src, src / "drain.for", HERE / "b2_drain.for", "-o", work / "reference"],
                   cwd=work, check=True)
    for mode in ("daily", "hourly"):
        check(mode, args.replay.resolve(), work, env)


if __name__ == "__main__":
    main()
