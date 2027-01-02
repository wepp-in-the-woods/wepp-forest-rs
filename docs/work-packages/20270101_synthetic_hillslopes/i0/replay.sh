#!/bin/bash
# Run from the repository root, with a fresh destination outside the tree.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
repo=$(git rev-parse --show-toplevel)
py="$repo/.venv/bin/python"
rev=1872d0741c40138299178bd1e1627f0c7bbb04ce
mkdir "$1"
work=$(realpath "$1")
mkdir "$work/source"
mapfile -t support < "$here/support.txt"
git -C "$repo" archive "$rev" Cargo.toml Cargo.lock src third_party examples "${support[@]}" |
  tar xf - -C "$work/source"
cd "$work/source"
cargo build --release --offline --locked
cp target/release/wepp-forest-rs "$work/released"
"$py" -B "$here/observe.py"
cargo build --release --offline --locked
cp target/release/wepp-forest-rs "$work/instrument"
cd "$work"
sha256sum released instrument > binaries.txt
"$py" -B "$here/pilot.py" suite released instrument 8
cmp "$here/manifest.json" suite/manifest.json
"$py" -B "$here/check.py" suite > checked.log
for name in checks profiles parity ledgers opening
do
    cmp "suite/results/$name.csv" "$here/$name.csv"
done
cmp "$here/hashes.csv" suite/hashes.csv
sha256sum suite/hashes.csv
