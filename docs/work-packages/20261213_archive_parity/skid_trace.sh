#!/usr/bin/env bash
# Run from the Rust repository root. All probes go into a new directory.
set -euo pipefail
pkg=$(realpath "$(dirname "$0")")
work=$(realpath -m "${1:?supply a new directory}")
forest=$(realpath "${2:?supply a Forest clone}")
mkdir "$work"
export PATH=/usr/bin:/bin:$PATH FC=/usr/bin/gfortran TMPDIR="$work"
git -C "$forest" archive a430e57c95d2b0089858a50c3f963b3d048aee4a src fpm-src | tar -xC "$work"
(
    cd "$work/src"
    make clean
    make -j12 wepp_hill
    cp wepp_hill ../clean
    patch --fuzz=0 -p2 <"$pkg/skid_native.diff"
    make -j12 wepp_hill
) >"$work/build.log" 2>&1
python3 -B tools/stage_hillslope.py forest2006/skid-sandy-loam/p23.run "$work/probe"
(cd "$work/probe/runs" && "$work/src/wepp_hill" <p23.run >../log)
grep -E '^ (PATH|SOIL|FINE|ENERGY|LEFT) ' "$work/probe/log"
for lane in parent fixed; do
    rev=841fed275d51f5fcc90fb94fa5788a65cee1db5d
    if [[ $lane == fixed ]]; then rev=ca31c75c64fa86fd3a181132ede571f974ccafe5; fi
    dir="$work/$lane"
    mkdir "$dir"
    git archive "$rev" Cargo.lock Cargo.toml src examples third_party | tar -xC "$dir"
    (
        cd "$dir"
        export CARGO_TARGET_DIR="$dir/target"
        cargo build --release --locked --bin wepp-forest-rs >build.log 2>&1
    )
    python3 -B "$pkg/run.py" "$dir/data" "$work/clean" "$work/clean" \
        "$dir/target/release/wepp-forest-rs" --only 1526
    python3 -B "$pkg/compare.py" "$dir/data" --only 1526
    for field in wat element; do
        cmp "$work/probe/output/H23.$field.dat" "$dir/data/1526/forest/output/H23.$field.dat"
    done
    grep '^1526,runoff_mm,' "$dir/data/metrics.csv"
    grep -E '^1,(2,9[89]|3,61),' "$dir/data/1526/rust/daily.csv"
done
