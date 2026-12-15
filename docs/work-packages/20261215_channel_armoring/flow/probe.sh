#!/usr/bin/env bash
set -euo pipefail
pkg=$(dirname "$(realpath "$0")")
work=$(realpath -e "$1")
cp -r "$work/build" "$work/settling"
cat "$pkg/settling.rs" >> "$work/settling/src/channel.rs"
CARGO_TARGET_DIR="$work/target" cargo test --manifest-path "$work/settling/Cargo.toml" --locked --release --bin wepp-forest-rs settling_capacity_probe -- --nocapture
