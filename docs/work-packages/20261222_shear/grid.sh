#!/usr/bin/env bash
# Compare both production routines directly to the revision before sharing.
set -euo pipefail
dest=$(realpath "$1")
mkdir "$dest/grid"
for file in third_party/openwepp/erosion/erosion_operands.rs src/channel_capacity.rs; do
    git show "043eb620:$file" > "$dest/grid/old_$(basename "$file")"
    cp "$file" "$dest/grid/"
done
cp "$(dirname "$0")/grid.rs" "$dest/grid/"
# Supply the identical error types and validation helper to both operand modules.
echo '#[derive(Debug)]' > "$dest/grid/errors.rs"
sed -n '/^pub enum DirectRuntimeError/,/^fn validate_nonnegative_direct_m/{ /^fn validate_nonnegative_direct_m/!p; }' src/continuous/erosion.rs >> "$dest/grid/errors.rs"
rustc --edition 2024 -O --extern wepp_forest_rs=target/release/libwepp_forest_rs.rlib \
    -L dependency=target/release/deps "$dest/grid/grid.rs" -o "$dest/grid/check"
"$dest/grid/check"
