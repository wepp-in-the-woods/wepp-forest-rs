#!/usr/bin/env bash
set -eu
src="$1/src"
dest="$1/plane"
mkdir -p "$dest"
sed '/^use super::hourly;/,$d' "$src/continuous/d6.rs" >"$dest/d6.rs"
cp "$src/infiltration.rs" "$src/event/ponding.rs" "$(dirname "$0")/plane.rs" "$dest"
rustc -A dead_code --edition 2024 "$dest/plane.rs" -o "$dest/check"
"$dest/check"
