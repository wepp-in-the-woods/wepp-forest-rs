#!/usr/bin/env bash
# Historical diagnostic only. All extractions and builds go into a new directory.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
port=$(cd "$here/../../.." && pwd)
donor=${1:-"$port/../openWEPP"}
pin=ce22bcd2248800d7cd254a8ee5e6c3177e09ffb2
work=$(mktemp -d)
printf 'Scratch directory %s\n' "$work"
git -C "$port" rev-parse HEAD
git -C "$donor" archive "$pin" crates/openwepp-hillslope-orchestrator/src/{ofe_routing,ofe_routing.rs} |
    tar -x -C "$work" --strip-components=2
git -C "$donor" show "$pin:tests/fixtures/disturbed_native_route_coefficients/p1.man" > "$work/native.man"
git -C "$donor" show "$pin:tests/fixtures/infile/management/canonical_forest_nonzero_ow_lanuse_1.man.yaml" > "$work/forest.man.yaml"
cp "$port/examples/delicate-game/p1.man" "$work/legacy.man"
cd "$work"
printf '[package]\nname = "laned_review"\nversion = "0.1.0"\nedition = "2024"\n' > Cargo.toml
echo 'pub mod ofe_routing;' > src/lib.rs
cp src/ofe_routing.rs full.rs
printf 'pub mod %s;\n' friction profile kinematic_wave cascade > src/ofe_routing.rs
cargo test --offline --release --lib
cp full.rs src/ofe_routing.rs
cargo test --offline --release --lib
printf '\n[dependencies]\nopenwepp-input-contract = { package = "wepp-forest-input-contract", path = "%s" }\n' \
    "$port/third_party/openwepp/crates/openwepp-input-contract" >> Cargo.toml
cp "$here/probe.rs" src/main.rs
cargo run --offline
