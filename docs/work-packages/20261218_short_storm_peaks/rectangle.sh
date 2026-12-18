#!/usr/bin/env bash
# Run the independent inlet pulse through the diagnostic build named in run.txt.
set -eu
package=$(dirname "$0")
build=target/subhourly/$1
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cp "$build"/model/src/{channel*,pass_boundary,pass_store}.rs "$work/"
cat "$package/rectangle.rs" >>"$work/channel.rs"
cat >"$work/main.rs" <<'RS'
mod channel;
mod channel_capacity;
mod pass_boundary;
mod pass_store;
fn main() {
    std::thread::spawn(channel::rectangle).join().unwrap();
}
RS
deps=$build/target/release/deps
args=()
for entry in openwepp_input_contract=wepp_forest_input_contract \
             openwepp_climate_runtime_adapter=wepp_forest_climate \
             wepp_forest_rs rayon zerocopy tempfile; do
    libs=("$deps"/lib"${entry#*=}"-*.rlib)
    test "${#libs[@]}" -eq 1
    args+=(--extern "${entry%=*}=${libs[0]}")
done
rustc --edition 2024 -A dead_code -O -L "$deps" "${args[@]}" "$work/main.rs" -o "$work/rectangle"
RUST_MIN_STACK=67108864 "$work/rectangle"
