#!/usr/bin/env bash
# Run from the repository root. Both sources use identical field inputs.
set -euo pipefail
out=$(realpath "${1:?new output folder}")
mkdir "$out"
p=docs/work-packages/20261216_science_110
if [[ -n ${2:-} ]]; then
    cp "$2" "$out/data.xlsx"
else
    curl -fsSL https://ndownloader.figshare.com/files/44526458 -o "$out/data.xlsx"
fi
export FIELD_ROWS="$out/events.csv"
"${PYTHON:-python3}" -B "$p/kimberly.py" "$out/data.xlsx" "$FIELD_ROWS"
for side in parent revised; do
    root="$out/$side"
    mkdir "$root"
    if [[ $side == parent ]]; then
        git archive 36c3c575b8b848a145ccd7053966f1e44487f023 Cargo.toml Cargo.lock src third_party examples tests | tar -x -C "$root"
        gross='[0.; 2]'
        routine=furrow
    else
        cp -r Cargo.toml Cargo.lock src third_party examples tests "$root/"
        gross='[[0.; 2]; CELLS]'
        routine=spatial_furrow
    fi
    mkdir -p "$root/docs"
    cp -r docs/work-packages "$root/docs/"
    sed "s/GROSS_ARRAY/$gross/;s/\.furrow(/.$routine(/" "$p/field_probe.rs" >> "$root/src/continuous/erosion/timed/tests.rs"
    export FIELD_OUT="$out/$side.csv"
    cargo test --locked --manifest-path "$root/Cargo.toml" --lib kimberly_transport -- --nocapture > "$out/$side.log" 2>&1 ||
        { tail -20 "$out/$side.log"; exit 1; }
    test "$(wc -l < "$FIELD_OUT")" -eq 284
done
"${PYTHON:-python3}" -B "$p/score.py" "$out" > "$out/summary.csv"
