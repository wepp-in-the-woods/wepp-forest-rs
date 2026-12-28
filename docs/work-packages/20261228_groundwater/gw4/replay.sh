#!/usr/bin/env bash
# Manual GW4 replay from the repository root. Requires the local D7b archive.
set -euo pipefail
archive=${1:?supply D7b archive root}
out=${2:?supply a fresh scratch directory}
study="$PWD/docs/work-packages/20261228_groundwater/gw4"
py="$PWD/.venv/bin/python"
mkdir -p "$out"
out=$(realpath "$out")
archive=$(realpath "$archive")
mkdir "$out/code"
git archive 5caff6c2 Cargo.toml Cargo.lock examples third_party src | tar -x -C "$out/code"
ln -s "$PWD/tests" "$out/code/tests"
ln -s "$PWD/docs" "$out/code/docs"
(
    cd "$out/code"
    git apply "$study/hourly.patch"
    cargo build --locked --release --bin wepp-forest-rs
)
for pair in blackwood:101 blackwood:102 map:1 map:2; do
    folder=${pair%:*}
    id=${pair#*:}
    prefix="$out/$folder$id"
    "$out/code/target/release/wepp-forest-rs" write-pass \
        "$archive/$folder/runs/p$id.run.toml" > "$prefix.hbp" 2> "$prefix.log"
    cmp "$prefix.hbp" "$archive/$folder/output/H$id.hbp"
done
"$py" -B "$study/extract.py" "$archive" "$out"
rustc --edition 2024 -O "$study/study.rs" -o "$out/study"
"$py" -B "$study/analyze.py" "$out" "$out/results"
cp src/groundwater.rs "$out/code/src/"
(
    cd "$out/code"
    echo 'pub mod groundwater;' >> src/lib.rs
    git apply "$study/bed.patch"
    cargo test --release --locked --lib gw4_wet_bed -- --nocapture > "$out/bed.log"
)
grep -E '^(receiver|empty|blocked|partial),' "$out/bed.log" > "$out/results/bed.csv"
for original in "$study"/*.csv; do
    cmp "$original" "$out/results/${original##*/}"
done
