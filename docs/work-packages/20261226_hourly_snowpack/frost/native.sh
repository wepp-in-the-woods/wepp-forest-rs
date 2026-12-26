#!/usr/bin/env bash
# Read-only comparison of the same captured profile with no hourly process.
set -euo pipefail
export PATH=/usr/bin:/bin
here=$(cd "$(dirname "$0")" && pwd)
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
# Suppress the withdrawal in layer 3 only. Keep all other layers unchanged.
awk 'NF==10 && ++layer==3 {$7=$6} {print}' "$here/niwot.in" > "$scratch/control.in"
for rev in db053dbdf7e879cd65383f07b7a8d2dee46d3253 95067434e58192613f8209929389b337e0cb1d34; do
    mkdir "$scratch/$rev"
    git -C "$1" archive "$rev" src/frwatc.for 'src/*.inc' | tar -x -C "$scratch/$rev"
    src="$scratch/$rev/src"
    gfortran -O2 -std=legacy -fcheck=all -ffpe-trap=invalid,zero,overflow \
        -finit-local-zero -fno-align-commons -mcmodel=medium -no-pie -I "$src" \
        "$here/transfer.for" "$src/frwatc.for" -o "$scratch/$rev/run"
done
for exe in "$scratch"/*/run; do
    echo "$(basename "$(dirname "$exe")")"
    echo 'Control, then captured target. Columns give opening, closing and difference in metres.'
    "$exe" < "$scratch/control.in"
    "$exe" < "$here/niwot.in"
done
