#!/bin/bash
set -eu
s=$1
cp "$(dirname "$0")/scan.rs" "$s/"
deps="$s/probe/target/release/deps"
sed -n '23,37p;1015,1047p' "$s/probe/src/pass_store.rs" > "$s/convert.rs"
rustc --edition=2024 -O -L "dependency=$deps" \
    --extern openwepp_input_contract="$(echo "$deps"/libwepp_forest_input_contract-*.rlib)" \
    --extern wepp_forest_rs="$s/probe/target/release/libwepp_forest_rs.rlib" \
    "$s/scan.rs" -o "$s/scan"
