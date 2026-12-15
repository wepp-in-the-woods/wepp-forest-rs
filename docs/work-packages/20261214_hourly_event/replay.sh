#!/usr/bin/env bash
# From the Rust repository, give a new scratch path, Forest checkout,
# Disturbed study directory and hourly sediment study directory.
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
repo=$(realpath "$pkg/../../..")
work=$(realpath -m "$1")
forest=$(realpath "$2")
data=$(realpath "$3")
trial=$(realpath "$4")
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
mkdir "$work"
mkdir "$work"/{base,ref,water}
export TMPDIR="$work" OPENBLAS_NUM_THREADS=1
cd "$repo"
git archive 911211cb69a78e3b01c6ff0db097057118678f30 Cargo.lock Cargo.toml examples src third_party | tar -xC "$work/base"
git -C "$forest" archive 23918d27f54dde8e45ee55b244080f1091fec517 src fpm-src | tar -xC "$work/ref"
PATH=/usr/bin:/bin:$PATH make -C "$work/ref/src" -j12 wepp_hill
unset CARGO_TARGET_DIR
(cd "$work/base" && cargo build --locked --release)
cargo test --workspace --locked
cargo build --locked --release
bin=$repo/target/release/wepp-forest-rs
base=$work/base/target/release/wepp-forest-rs
native=$work/ref/src/wepp_hill
sha256sum "$bin" "$base" "$native"
"$py" -B "$pkg/archive.py" "$work/parent" "$base"
"$py" -B "$pkg/archive.py" "$work/final" "$bin"
"$py" -B "$pkg/check.py" "$work" final
# Expose existing storage and trace columns on all decks in scratch.
cp -r Cargo.lock Cargo.toml src third_party examples "$work/water/"
sed -i 's/if tiles || furrows {/if true {/g' "$work/water/src/continuous/mod.rs"
(cd "$work/water" && cargo build --release --locked)
"$py" -B "$pkg/archive.py" "$work/warchive" "$work/water/target/release/wepp-forest-rs"
"$py" -B "$pkg/balance.py" "$work" final
"$py" -B "$pkg/stage.py" "$work" "$base" "$native"
"$py" -B "$pkg/run.py" "$work" "$bin"
"$py" -B "$pkg/native.py" "$work"
"$py" -B "$pkg/disturbed.py" "$work" "$bin" "$data" "$trial"
"$py" -B "$pkg/extreme.py" "$work" "$bin" "$work/final"
road=$work/final/1600/runs
"$bin" hillslopes "$work/parquet" --write-pass 1 "$road/p1.run" \
    2 "$work/final/1637/runs/p45.run" 3 "$work/final/1143/runs/p395.run" \
    4 "$data/canonical/runs/p60.run"
"$py" -B "$pkg/delivery.py" "$work/parquet"
"$py" -B tools/run_m4.py --case sediment "$forest" "$work/m4"
"$py" -B "$pkg/route.py" "$work" "$bin" "$road"
