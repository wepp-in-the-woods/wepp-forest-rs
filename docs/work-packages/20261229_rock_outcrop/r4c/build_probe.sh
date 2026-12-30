#!/bin/bash
# Extract both reader implementations. Exclude tests, legacy conversion and I/O.
set -eu
w=$1
cp "$(dirname "$0")/probe.rs" "$w/"
for version in before srcbase/src; do
    source_file=$w/$version/pass_store.rs
    dest=$w/base.rs
    if [ "$version" != before ]; then dest=$w/candidate.rs; fi
    {
        sed -n '/^type Water =\|^struct Surface {/,/^impl Day {/p
                /^    pub fn arrivals(/,/^struct Hill</{ /^struct Hill</!p; }
                /^fn zero_export(/,/^\/\/ GW3/{ /^\/\/ GW3/!p; }
                /^fn convert(/,/^impl Recharge {/{ /^impl Recharge {/!p; }' "$source_file"
    } | sed -E 's/^enum Surface/pub enum Surface/;s/^struct Surface/pub struct Surface/;s/^    fn (inflow|weights)/    pub fn \1/;s/^fn (retained|convert)/pub fn \1/' > "$dest"
done
deps=$w/srcbase/target/release/deps
rustc --edition=2024 -O -L "dependency=$deps" \
    --extern openwepp_input_contract="$(echo "$deps"/libwepp_forest_input_contract-*.rlib)" \
    --extern wepp_forest_rs="$w/srcbase/target/release/libwepp_forest_rs.rlib" \
    "$w/probe.rs" -o "$w/probe"
