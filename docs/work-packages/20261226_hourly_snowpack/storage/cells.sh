#!/bin/bash
# Run from the repository root with a fresh scratch directory and the N5 archive.
set -euo pipefail
here=$PWD/docs/work-packages/20261226_hourly_snowpack/storage
work=$(realpath "$1")
archive=$(realpath "$2")
src=$work/forest
mkdir "$src"
git archive 962f64463dcb333672587a4aa91de20ec024cdbc \
    Cargo.toml Cargo.lock src third_party examples docs/run-files/v1 \
    docs/work-packages/{20261212_alfalfa_frost,20261212_tile_inlet,20261213_hourly_tile,20261213_sediment_precision} |
    tar -x -C "$src"
cat "$here/cells.rs" >> "$src/src/continuous/soil.rs"
.venv/bin/python -B "$here/cells.py" stage "$src" "$archive"
(cd "$src" && cargo test --locked --lib horizon_accounting)
.venv/bin/python -B "$here/cells.py" compare "$src"
