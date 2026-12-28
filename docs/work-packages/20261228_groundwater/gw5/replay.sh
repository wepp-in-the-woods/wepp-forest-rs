#!/usr/bin/env bash
# Manual GW5 full histories and early 2.2 recheck. Run from the repository root.
set -euo pipefail
archive=$(realpath "${1:?D7b archive}")
gw0=$(realpath "${2:?GW0 scratch containing baseline, scale and bench}")
native=$(realpath "${3:?GW3 installed Python package root}")
out=$(realpath "${4:?fresh scratch directory}")
study=$PWD/docs/work-packages/20261228_groundwater/gw5
bench=$PWD/docs/work-packages/20261219_watershed_sediment_outputs
py=$PWD/.venv/bin/python
mkdir -p "$out"
export TMPDIR=$out
mkdir "$out/code"
ln -s "$gw0/baseline" "$out/baseline"
git archive 8a2c44e3 Cargo.toml Cargo.lock examples third_party src | tar -x -C "$out/code"
for item in docs tests tools diagnostics README.md; do
    ln -s "$PWD/$item" "$out/code/$item"
done
(
    cd "$out/code"
    git apply "$study/writer.patch"
    cp "$study/projection.rs" src/continuous/parquet/
    cargo fmt --all --check
    cargo test --workspace --locked
    cargo build --release --locked -p wepp-forest-input-contract
    cargo build --release --locked --bin wepp-forest-rs
    cp target/release/wepp-forest-rs "$out/candidate"
    rustc --edition=2024 -O -L dependency=target/release/deps \
        --extern openwepp_input_contract=target/release/libwepp_forest_input_contract.rlib \
        "$study/read.rs" -o "$out/read"
)
WEPP_FOREST_TEST_BIN=$out/candidate "$py" -B -m unittest discover -s tools
"$py" -B "$study/stage.py" "$archive" "$out"
(cd "$out" && sha256sum -c "$study/decks.sha256")
bash "$study/histories.sh" "$out" > "$out/progress"
cmp "$archive/blackwood/output/H581.hbp" "$out/v1-581.hbp"
"$py" -B "$study/contracts.py" "$out"
(
    cd "$out/code"
    git apply "$study/observe.patch"
    cargo build --release --locked --bin wepp-forest-rs
    cp target/release/wepp-forest-rs "$out/observe"
    git apply -R "$study/observe.patch"
)
for i in 2 3 101 102 581; do
    "$out/observe" write-pass "$out/decks/$i/v2.run.toml" > "$out/obs-$i.hbp" 2> "$out/obs-$i.log"
done
PYTHONPATH=$native "$py" -B "$study/verify.py" "$out"
cmp "$out/results.csv" "$study/results.csv"
"$py" -B "$bench/benchmark.py" gw5 "$gw0/scale/runs/gw.toml" "$out" "$out/isolated" \
    --models baseline candidate --repeat 6 --threads 8 --cpu-list 16-23 --pass-mib 512
"$py" -B "$study/budget.py" "$out/isolated" "$gw0"
