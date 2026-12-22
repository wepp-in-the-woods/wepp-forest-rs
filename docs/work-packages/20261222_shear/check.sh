#!/usr/bin/env bash
# Compare every diagnostic table with the corrected eight-deck reference.
set -euo pipefail
s=docs/work-packages/20261222_controls
w=$(realpath "$1")
prior=$(realpath "$2")
cp "$s/readback.rs" "$w/1/examples/"
(cd "$w/1" && cargo build --release --locked --offline --example readback)
.venv/bin/python -B "$s/verify.py" "$prior" "$w" "$w/results"
for file in "$s"/*.csv; do
    cmp "$file" "$w/results/$(basename "$file")"
done
