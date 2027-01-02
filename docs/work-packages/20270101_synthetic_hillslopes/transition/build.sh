#!/bin/bash
# Extract the pinned tree again before each diagnostic or timing build.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
work=$(realpath "$1")
shift
mapfile -t support < "$here/../i0/support.txt"
mkdir -p "$work/source"
git archive 1872d0741c40138299178bd1e1627f0c7bbb04ce Cargo.toml Cargo.lock src third_party examples "${support[@]}" | tar xf - -C "$work/source"
python=$PWD/.venv/bin/python
cd "$work/source"
"$python" -B "$here/patch.py" "$@"
cargo build --release --locked --offline
cp target/release/wepp-forest-rs "$work/${1:+release-}${1:-research}"
