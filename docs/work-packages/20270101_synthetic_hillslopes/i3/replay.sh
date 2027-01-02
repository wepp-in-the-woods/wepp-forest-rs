#!/bin/bash
# Run at the repository root with a new directory outside the tree.
set -euo pipefail
here=$(realpath "$(dirname "$0")")
i0="$here/../i0"
py="$(git rev-parse --show-toplevel)/.venv/bin/python"
mkdir "$1"
work=$(realpath "$1")
mkdir "$work/source"
mapfile -t support < "$i0/support.txt"
git archive 1872d0741c40138299178bd1e1627f0c7bbb04ce Cargo.toml Cargo.lock src third_party examples "${support[@]}" | tar xf - -C "$work/source"
cd "$work/source"
"$py" -B "$i0/observe.py"
for mode in trace fixed
do
    "$py" -B "$here/../i1/trace.py" "$mode"
    cargo build --locked --release --offline
    cp target/release/wepp-forest-rs "$work/$mode"
    "$py" -B "$here/run.py" "$work" "$mode"
done
"$py" -B "$here/analyze.py" "$work" > "$work/audit.log"
for file in daily classes differences balances totals sections hourly profiles
do
    cmp "$work/results/$file.csv" "$here/$file.csv"
done
"$py" -B "$here/render.py" "$work/results/data.json" "$work/cover.html"
cmp "$work/cover.html" "$here/../cover.html"
