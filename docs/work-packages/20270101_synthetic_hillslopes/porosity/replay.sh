#!/bin/bash
# From the repository root, give a new scratch directory and process count.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
py="$(git rev-parse --show-toplevel)/.venv/bin/python"
mkdir "$1"
root=$(realpath "$1")
mkdir "$root/source"
mapfile -t support < "$here/../i0/support.txt"
git archive b9e97ca5a8392fac6769eeac8c4e501c754cf332 Cargo.toml Cargo.lock src third_party examples "${support[@]}" | tar xf - -C "$root/source"
cd "$root/source"
cargo build --release --locked --offline
cp target/release/wepp-forest-rs "$root/model"
"$py" -B "$here/../i0/observe.py"
"$py" -B "$here/observe.py"
cargo build --release --locked --offline
cp target/release/wepp-forest-rs "$root/trace"
"$py" -B "$here/run.py" "$root" "${2:-6}"
"$py" -B "$here/analyze.py" "$root"
"$py" -B "$here/comparisons.py" "$root/results"
for file in balances annual sections totals hourly comparisons
do
    cmp "$root/results/$file.csv" "$here/$file.csv"
done
"$py" -B "$here/render.py" "$root/porosity.html"
cmp "$root/porosity.html" "$here/../porosity.html"
