#!/usr/bin/env bash
set -euo pipefail
dir=$(realpath "$1")
script=$(realpath "$(dirname "$0")")
mkdir "$dir/tree"
git archive 4587bff76786f90c2289cb1a80aa50fc3dafd5de Cargo.toml Cargo.lock src third_party examples | tar -x -C "$dir/tree"
cd "$dir/tree"
python3 -B "$script/observe.py"
cargo build --release --locked -j 14
