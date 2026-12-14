#!/usr/bin/env bash
# From wepp-forest-rs, pass a new scratch directory and a Forest checkout.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?provide a new output directory}")
forest=$(realpath "${2:?provide a Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
git -C "$forest" archive 77f6f327fbb3081ab3685af17b7a20b7802a8287 src fpm-src | tar -xC "$work"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../clean
    patch --fuzz=0 -p2 <"$pkg/p351_native.diff"
    make -j12 wepp_hill
) >"$work/build.log" 2>&1
for lane in parent fixed; do
    rev=87f5783f58a9198d3964e9a580d9efe4edb37daf
    if [[ $lane == fixed ]]; then rev=75783ed1abe9d9a9abb1a7490aa73693dbfdd871; fi
    dir="$work/$lane"
    mkdir "$dir"
    git archive "$rev" Cargo.lock Cargo.toml src examples third_party | tar -xC "$dir"
    (
        cd "$dir"
        export CARGO_TARGET_DIR="$dir/target"
        patch --fuzz=0 -p1 <"$pkg/p351_rust.diff"
        cargo build --release --locked --bin wepp-forest-rs
    ) >"$dir/build.log" 2>&1
    python3 -B "$pkg/run.py" "$dir/data" "$work/src/wepp_hill" "$work/clean" \
        "$dir/target/release/wepp-forest-rs" --only 1099
    python3 -B "$pkg/compare.py" "$dir/data" --only 1099
done
python3 -B tools/stage_hillslope.py cloud/md/mdobre-foursquare-fovea/wepp/runs/p351.run "$work/control"
(cd "$work/control/runs" && "$work/clean" <p351.run >../log)
for lane in parent fixed; do
    for field in wat element; do
        cmp "$work/control/output/H351.$field.dat" "$work/$lane/data/1099/forest/output/H351.$field.dat"
    done
done
python3 - "$work" <<'PY'
from pathlib import Path
from struct import pack
import sys

def read(lane, model):
    folder = Path(sys.argv[1]) / lane / "data" / "1099" / model
    result = {}
    with (folder / "log").open() as stream:
        for line in stream:
            row = line.split()
            if row and row[0] in ("IN", "OUT"):
                year, day, ofe, hour = map(int, row[1:5])
                key = year, day, hour, ofe, row[0]
                assert key not in result
                result[key] = pack("12f", *map(float, row[5:]))
            elif row[:1] == ["PRE"] and lane == "fixed":
                print(line.strip())
    assert len(result) == 400 * 24 * 5 * 2
    return result

native = read("fixed", "forest")
before = read("parent", "rust")
assert before.keys() == native.keys()
assert before[2020, 1, 1, 3, "IN"] == native[2020, 1, 1, 3, "IN"]
assert before[2020, 1, 1, 3, "OUT"] != native[2020, 1, 1, 3, "OUT"]
assert before[2021, 34, 1, 3, "OUT"] != native[2021, 34, 1, 3, "OUT"]
assert read("fixed", "rust") == native
print(len(native), "hourly input and output records match in single precision")
PY
