#!/usr/bin/env bash
set -euo pipefail
repo="$(cd "${1:?supply the wepp-forest-rs repository path}" && pwd)"
cd "$(dirname "$0")"
rev=260dc20c940a91834afe1c781706e31eb6d2cd16
git -C "$repo" cat-file -e "$rev^{commit}"
mkdir src-tree
git -C "$repo" archive "$rev" | tar -xf - -C src-tree
cd src-tree
patch --batch -p1 < ../friction.patch
export CARGO_TARGET_DIR="$PWD/target"
cargo build --locked --release --bin wepp-forest-rs -j2
cp target/release/wepp-forest-rs ../probe
cargo test --locked --release --lib -j2 blackwood_fixed_excess_friction_probe -- --nocapture > ../fixed.log 2>&1
grep '1 passed' ../fixed.log
