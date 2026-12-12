#!/usr/bin/env bash
# From any directory, pass an unused scratch directory and a Forest repository.
set -euo pipefail
pkg=$(cd "$(dirname "$0")" && pwd)
root=$(git -C "$pkg" rev-parse --show-toplevel)
mkdir "$1"
work=$(cd "$1" && pwd)
export TMPDIR="$work" CARGO_TARGET_DIR="$work/rs/target"
mkdir "$work/rs" "$work/for"
revision=${3:-b1a06f820c13a2bcfdc81dae2c460430f6c1e56f}
git -C "$root" archive "$revision" | tar -x -C "$work/rs"
git -C "$2" archive 48e50aa5b3c6bd3d17d820ca565e981163bf1a7a src fpm-src | tar -x -C "$work/for"
patch --fuzz=0 -d "$work/for" -p1 < "$pkg/forest.diff"
patch --fuzz=0 -d "$work/for" -p1 < "$pkg/thaw/trace.diff"
(cd "$work/for/src" && make clean && make -j4 wepp_hill)
cd "$work/rs"
cargo build --release --locked
python3 docs/work-packages/20261211_agricultural_management/replay.py "$work/ag" --check-harvest
patch --fuzz=0 -p1 < "$pkg/rust.diff"
cargo build --release --locked
cd "$work"
python3 "$pkg/check.py"
