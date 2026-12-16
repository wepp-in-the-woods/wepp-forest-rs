#!/usr/bin/env bash
# Run from the Rust repository root with an unused scratch path.
set -euo pipefail
work=$(realpath "${1:?new output directory}")
pyo=${2:-/workdir/wepppyo3}
forest=${3:-/workdir/wepp-forest}
py=${PYTHON:-/workdir/wepppy/.venv/bin/python}
pkg=$(dirname "$0")
parent=fd01cc0c642a5c0e2703837d7708961edc458782
mkdir "$work"
git rev-parse HEAD > "$work/producer"
git -C "$pyo" archive "$parent" release/linux/py312/wepppyo3/__init__.py \
    release/linux/py312/wepppyo3/wepp_interchange wepp_interchange/tests/fixtures/hourly-reporting |
    tar -x -C "$work"
for profile in hourly sources; do
    mkdir "$work/$profile"
    cp "$work/wepp_interchange/tests/fixtures/hourly-reporting/$profile.hbp" "$work/$profile/H1.hbp"
done
cargo build --release --locked
cargo build --release --locked -p wepp-forest-input-contract
rustc --edition=2024 -L dependency=target/release/deps \
    --extern wepp_forest_input_contract=target/release/libwepp_forest_input_contract.rlib \
    "$pkg/reference.rs" -o "$work/reference"
unset WEPP_WQ_CONFIG WEPP_WQ_BUDGET_FILE
"$py" -B "$pkg/../20261216_mr10_mr12_channel/grand_lake.py" "$work/routed" --check-onset
"$py" -B "$pkg/../20261216_mr13_operations/replay.py" "$work/wq" --verify --forest "$forest"
"$py" -B "$pkg/../20261216_mr14_reporting/replay.py" "$work/calendar"

# Distinct nonzero baseflow and seepage after the EVENT arrays. Synthetic
# coefficients per day for testing field order, with 200 mm initial storage.
mkdir "$work/groundwater"
cp "$work/routed/midnight/p1.cli" "$work/groundwater"
printf '200\n0.04\n0.02\n1\n' > "$work/groundwater/gwcoeff.txt"
sed '/^\[inputs\]$/a gwcoeff = "gwcoeff.txt"' "$work/routed/midnight/p1.run.toml" \
    > "$work/groundwater/p1.run.toml"
target/release/wepp-forest-rs write-pass "$work/groundwater/p1.run.toml" 1 > "$work/groundwater/H1.hbp"

# Same archived tile input in daily (2.0) and hourly (2.2) modes.
inputs=docs/ablation/20261207_tile_drain_hydraulics/artifacts/repro/inputs
for mode in daily hourly; do
    dest="$work/tile-$mode"
    mkdir -p "$dest/runs" "$dest/output"
    git -C "$forest" archive b96bfced25b7388e930100693f5549df93375a99 "$inputs" |
        tar -x -C "$dest/runs" --strip-components=6
    if [[ $mode == hourly ]]; then touch "$dest/runs/wepp_ui.txt"; fi
    "$py" -B tools/convert_run.py "$dest/runs/p2.run"
    target/release/wepp-forest-rs write-pass "$dest/runs/p2.run.toml" 2 > "$dest/H2.hbp"
done
