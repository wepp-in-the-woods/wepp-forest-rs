#!/usr/bin/env bash
# Run inside a private copy of the Rust tree after applying held_width.patch.
set -euo pipefail
work=$1
test "$(head -1 "$work/blackwood_widths.csv" | cut -d, -f8)" = archived_wepp_m
awk -F, 'BEGIN { print "[" } NR>1 { print $8 "f32," } END { print "]" }' "$work/blackwood_widths.csv" > src/old_widths.rs
mkdir -p "$work/held_width"
cargo build --release --locked
for pa in 19 10; do
    routed="$work/rust/t$pa"
    target/release/wepp-forest-rs watershed "$routed/runs/pw0.run" "$work/held_width/t$pa" --threads 5 --forest-sources
    for file in chan.out chanwb.out; do
        cmp "$routed/routed/$file" "$work/held_width/t$pa/$file"
    done
done
