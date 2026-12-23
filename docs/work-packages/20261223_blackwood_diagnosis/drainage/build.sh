#!/usr/bin/env bash
set -euo pipefail
dir=$(realpath "$1")
script=$(realpath "$(dirname "$0")")
mkdir "$dir/tree"
git archive fd74808543b620dd1bed8b90b78678e1c182919e Cargo.toml Cargo.lock src third_party examples | tar -x -C "$dir/tree"
cd "$dir/tree"
python3 -B "$script/observe.py"
cargo build --release --locked -j 14
