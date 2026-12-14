#!/usr/bin/env bash
# Run from wepp-forest-rs. Both revisions and the one-call substitution stay in scratch.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?supply a new scratch directory}")
forest=$(realpath "${2:?supply a Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
git -C "$forest" archive a430e57c95d2b0089858a50c3f963b3d048aee4a src fpm-src | tar -xC "$work"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../clean
    patch --fuzz=0 -p2 <"$pkg/p21_native.diff"
    make -j12 wepp_hill
) >"$work/build.log" 2>&1
mkdir "$work/rs"
git archive ca77be53eed86985d63ab2c113616437165533cb Cargo.lock Cargo.toml src examples third_party | tar -xC "$work/rs"
(
    cd "$work/rs"
    export CARGO_TARGET_DIR="$work/rs/target"
    cargo build --release --locked --bin wepp-forest-rs
) >>"$work/build.log" 2>&1
rust="$work/rs/target/release/wepp-forest-rs"
python3 -B "$pkg/run.py" "$work/base" "$work/clean" "$work/clean" "$rust" --only 1471
case_dir="$work/base/1471"
(
    cd "$case_dir/rust/runs"
    "$rust" run p21.run --trace 3 41 >"$work/rust.csv" 2>"$work/rust.log"
)
cmp "$work/rust.csv" "$case_dir/rust/daily.csv"
for lane in observe control; do
    dir="$work/$lane/1471"
    mkdir -p "$dir"
    cp "$work/base/status.csv" "$work/$lane/"
    ln -s "$case_dir/rust" "$dir/rust"
    python3 -B tools/stage_hillslope.py cloud/sy/symptomatic-plenty/wepp/runs/p21.run "$dir/forest"
    (
        cd "$dir/forest/runs"
        if [[ $lane == control ]]; then touch clear_index; fi
        "$work/src/wepp_hill" <p21.run >../log
        grep -q 'WEPP COMPLETED HILLSLOPE SIMULATION SUCCESSFULLY' ../log
    )
    python3 -B "$pkg/compare.py" "$work/$lane" --only 1471
    grep -E '^1471,(runoff_mm|deep_percolation_mm|transpiration_mm),' "$work/$lane/metrics.csv"
done
for field in wat element; do
    cmp "$case_dir/forest/output/H21.$field.dat" "$work/observe/1471/forest/output/H21.$field.dat"
done
python3 - "$work" <<'PY'
from pathlib import Path
from struct import pack
import sys
work = Path(sys.argv[1])

def read(lane):
    log = (work / lane / "1471/forest/log").read_text().splitlines()
    result = {}
    for line in log:
        row = line.split()
        if row and row[0] in ("STAND", "HARVESTED", "BEFORE", "INDEX", "AFTER"):
            print(lane, line.strip())
            if row[0] != "STAND":
                assert row[0] not in result
                result[row[0]] = list(map(float, row[1:]))
    return result

base, control = map(read, ("observe", "control"))
assert base["BEFORE"] == control["BEFORE"]
assert base["BEFORE"][:4] == [1992, 40, 2, 2]
assert base["HARVESTED"][2:] == [0.] * 4
assert base["HARVESTED"][0] == base["BEFORE"][4] > 0.
assert base["INDEX"][0] == base["BEFORE"][5] > 0.
assert control["INDEX"][0] == 0.
assert base["INDEX"][1] == control["INDEX"][1]
assert base["INDEX"][2] > control["INDEX"][2]
assert base["AFTER"][:2] == control["AFTER"][:2]
assert base["AFTER"][2] < control["AFTER"][2]
assert base["AFTER"][3] < control["AFTER"][3]
line, = [s for s in (work / "rust.log").read_text().splitlines()
         if s.startswith("before_growth ofe=2 ")]
print(line)
rust = dict(field.split("=") for field in line.split()[1:])
values = [float(rust[k]) for k in ("biomass_kg_m2", "root_m", "canopy", "lai")]
assert pack("4f", *control["AFTER"]) == pack("4f", *values)
PY
