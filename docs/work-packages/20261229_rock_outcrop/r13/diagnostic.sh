#!/bin/bash
# Experiment only. The four-column projection cannot print e.g. 1067.
set -euo pipefail
mkdir "$X/diagnostic"
git -C /workdir/cligen-rs-observed-hourly archive b63800b2508e8d12de19f2d2cb5185458393a43f \
    Cargo.lock Cargo.toml crates rust-toolchain.toml |tar xf - -C "$X/diagnostic"
cd "$X/diagnostic"
sed -i 's/append_f(out, r.radg, 4, 0);/append_f(out, r.radg, 5, 0);/' crates/cligen/src/output.rs
cargo build --release --bin cligen --locked --offline -j 10
sha256sum target/release/cligen
