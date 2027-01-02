#!/usr/bin/env bash
set -euo pipefail

wp="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$wp/../../.." && pwd)"
out="${1:-$wp}"

cd "$repo"
cargo test --locked --lib continuous::hsb
cargo test --locked --lib continuous::d6
cargo test --locked --test hsb_coupled
cargo build --release --locked --bin wepp-forest-rs
cargo run --release --locked --example hsb_benchmark -- "$out"
python3 -B "$wp/coupled.py" "$out"
python3 -B "$wp/check.py" "$out"
python3 -B "$wp/report.py" "$out"
