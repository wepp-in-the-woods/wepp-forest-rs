#!/bin/bash
set -eu
lib="$X/observer/target/release"
rustc --edition=2024 -L dependency="$lib/deps" --extern wepp_forest_rs="$lib/libwepp_forest_rs.rlib" \
    "$J/profiles.rs" -o "$X/profiles"
"$X/profiles" "$X" > "$X/resolved.csv"
