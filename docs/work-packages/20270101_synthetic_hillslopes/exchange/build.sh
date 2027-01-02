#!/bin/bash
# From the repository root. Use a new scratch tree.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
i0="$here/../i0"
py="$(git rev-parse --show-toplevel)/.venv/bin/python"
work=$(realpath "$1")
mkdir -p "$work/source"
mapfile -t support < "$i0/support.txt"
git archive 1872d0741c40138299178bd1e1627f0c7bbb04ce Cargo.toml Cargo.lock src third_party examples "${support[@]}" | tar xf - -C "$work/source"
cd "$work/source"
"$py" -B "$i0/observe.py"
"$py" -B "$here/../i1/trace.py" trace
"$py" -B "$here/patch.py"
cargo build --locked --release --offline
cp target/release/wepp-forest-rs "$work/research"
